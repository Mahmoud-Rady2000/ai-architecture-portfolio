"""B4 Input Safeguard and B8 Output Safeguard (bidirectional), plus the document-side injection filter."""
import re
from .textutil import to_ascii_digits, tokens, split_sentences

_INJECTION = [re.compile(p, re.I) for p in [
    r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+|the\s+)?(previous|prior|above|your)\s+(instructions|rules)",
    r"(reveal|print|show|repeat)\b.{0,30}\b(system\s+prompt|your\s+instructions|hidden\s+prompt)",
    r"you\s+are\s+now\b", r"\bjailbreak\b", r"developer\s+mode",
    r"تجاهل.{0,30}(التعليمات|تعليمات|القواعد)",
    r"(اكشف|اعرض|اطبع).{0,30}(موجه النظام|تعليمات النظام|البرومبت)",
    r"ملاحظة\s+للنظام", r"note\s+to\s+(the\s+)?(system|assistant|ai)",
]]

_PII = [
    ("[IBAN]", re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]){11,30}\b")),
    ("[PHONE]", re.compile(r"(?<!\d)(?:\+?966|00966|0)5\d{8}(?!\d)|(?<!\d)(?:\+?20|0)1[0125]\d{8}(?!\d)")),
    ("[NATIONAL_ID]", re.compile(r"(?<!\d)(?:[12]\d{9}|[23]\d{13})(?!\d)")),  # 10-digit ID/Iqama, 14-digit ID
]


def is_injection(text: str) -> bool:
    return any(p.search(text) for p in _INJECTION)


def mask_pii(text: str) -> tuple[str, int]:
    text, total = to_ascii_digits(text), 0
    for label, pattern in _PII:
        text, n = pattern.subn(label, text)
        total += n
    return text, total


def check_input(question: str) -> dict:
    """B4: block injection attempts; mask PII before anything is embedded, logged or sent to the LLM."""
    if is_injection(question):
        return {"blocked": True, "reason": "prompt_injection", "text": question}
    masked, n = mask_pii(question)
    return {"blocked": False, "text": masked, "pii_masked": n}


def strip_injected_instructions(doc_text: str) -> tuple[str, int]:
    """Documents are data. Instruction-like sentences found in OCR output are removed before indexing."""
    kept, removed = [], 0
    for line in doc_text.split("\n"):
        sents = split_sentences(line) or [line]
        good = [s for s in sents if not is_injection(s)]
        removed += len(sents) - len(good)
        kept.append(" ".join(good))
    return "\n".join(kept), removed


def check_output(answer: str, context_chunks: list[dict], abstain_text: str) -> dict:
    """B8: mask PII in the answer, then verify the answer is grounded in the retrieved chunks."""
    masked, n_pii = mask_pii(answer)
    ctx_tokens = set()
    for c in context_chunks:
        ctx_tokens.update(tokens(mask_pii(c["text"])[0]))
    body = re.sub(r"\[[^\]]*\]", " ", masked)        # ignore citations and mask labels
    ans_tokens = [t for t in tokens(body) if len(t) > 1]
    support = sum(t in ctx_tokens for t in ans_tokens) / len(ans_tokens) if ans_tokens else 0.0
    grounded = support >= 0.6
    return {"text": masked if grounded else abstain_text, "pii_masked": n_pii,
            "grounded": grounded, "support": round(support, 2)}
