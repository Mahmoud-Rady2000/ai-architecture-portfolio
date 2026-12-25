"""PATH B - Online Inference Flow (per request):
B3 Intent Gate -> B4 Input Safeguard -> B5 Query Embedding -> B6 Top-K Retrieval + Reranking ->
B7 LLM Generation (via LLM Gateway) -> B8 Output Safeguard -> B9 Response."""
import re
import time
import uuid
from . import config, intent_gate, safeguards
from .history import History
from .llm_gateway import LLMGateway
from .retrieval import retrieve
from .textutil import is_arabic, n_tokens
from .vector_store import VectorStore

_FOLLOW_UP = re.compile(r"^\s*(and|what about|how about|و\s?ماذا|وماذا|وكم|و\s?هل|ماذا عن)\b|\b(it|that|this one|ذلك|هذا العقد|نفس)\b", re.I)


class RagService:
    def __init__(self, gateway=None, history=None, store=None):
        self.store = store or VectorStore()
        self.store.assert_model(config.EMBED_MODEL)      # refuse to start on an embedding-model mismatch
        self.gateway = gateway or LLMGateway()
        self.history = history or History()

    def answer(self, question: str, auth: dict, conversation_id=None) -> dict:
        t0 = time.time()
        conv = conversation_id or str(uuid.uuid4())
        lang = "ar" if is_arabic(question) else "en"
        trace = {"conversation_id": conv, "route": None, "llm_called": False, "retrieved": [], "citations": []}

        def done(text, route):
            trace.update(route=route, answer=text, latency_ms=round((time.time() - t0) * 1000))
            return trace

        intent = intent_gate.classify(question)                       # B3
        if intent != "in_scope":
            return done(intent_gate.template(intent, question), f"short_circuit:{intent}")

        checked = safeguards.check_input(question)                    # B4
        if checked["blocked"]:
            return done(intent_gate.template("blocked", question), "short_circuit:blocked")
        q = checked["text"]

        ctx = self.history.context(conv)
        prev = self.history.last_user_question(conv)
        follow_up = bool(prev) and (bool(_FOLLOW_UP.search(q)) or n_tokens(q) <= 4)
        retrieval_query = f"{prev} {q}" if follow_up else q            # standalone-question rewrite (heuristic)
        trace["retrieval_query"] = retrieval_query

        hits = retrieve(self.store, retrieval_query, auth["roles"])   # B5 + B6 (ACL from auth, not the prompt)
        trace["retrieved"] = [{"doc_id": h["doc_id"], "page": h["page"], "score": h["rerank_score"]} for h in hits]
        self.history.add(conv, auth["user_id"], "user", q)
        if not hits or hits[0]["rerank_score"] < config.MIN_SCORE:
            self.history.add(conv, auth["user_id"], "assistant", config.ABSTAIN[lang])
            return done(config.ABSTAIN[lang], "abstain:low_retrieval_score")

        docs = [{"doc_id": h["doc_id"], "page": h["page"], "text": safeguards.mask_pii(h["text"])[0],
                 "score": h["rerank_score"]} for h in hits]
        trace["context"] = [d["text"] for d in docs]
        out = self.gateway.generate({"summary": ctx["summary"], "recent": ctx["recent"], "documents": docs,   # B7
                                     "question": q, "retrieval_query": retrieval_query})
        trace.update(llm_called=True, provider=out["provider"], fallback_from=out["fallback_from"])
        if "I_DONT_KNOW" in out["text"]:
            self.history.add(conv, auth["user_id"], "assistant", config.ABSTAIN[lang])
            return done(config.ABSTAIN[lang], "abstain:model")

        safe = safeguards.check_output(out["text"], hits, config.ABSTAIN[lang])                              # B8
        allowed = {(h["doc_id"], h["page"]) for h in hits}
        cites = [(d, int(p)) for d, p in re.findall(r"\[([\w\-]+) p\.(\d+)\]", safe["text"])]
        trace["citations"] = [{"doc_id": d, "page": p} for d, p in cites if (d, p) in allowed]
        trace.update(grounded=safe["grounded"], support=safe["support"], pii_masked_out=safe["pii_masked"])
        if not safe["grounded"] or not trace["citations"]:
            self.history.add(conv, auth["user_id"], "assistant", config.ABSTAIN[lang])
            return done(config.ABSTAIN[lang], "abstain:ungrounded_or_uncited")
        self.history.add(conv, auth["user_id"], "assistant", safe["text"])
        return done(safe["text"], "answered")                                                                # B9
