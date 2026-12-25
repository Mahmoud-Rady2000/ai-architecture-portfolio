# PoC - Arabic Document Q&A Bot (vertical slice)

Standard library only. Python 3.9+. Runs fully offline with the default `mock` LLM.

## Commands

| Command | What it shows |
|---|---|
| `python ingest.py --reset` | Path A. Per document: which tier parsed each page and its confidence, pages sent to the Review Queue, injected text removed. |
| `python ingest.py` (again) | Incremental sync: every unchanged file is skipped. Edit or delete a file in `data/raw/` and rerun to see delete-by-`doc_id`. |
| `python run_evals.py` | Golden set (10 cases) + 6 component checks + release gate. Exit code 1 if the gate fails. |
| `python web.py` | Demo UI at http://localhost:8000 with role picker and a trace under each answer. |
| `python chat.py --role sales` | Terminal chat. `-q "..."` asks one question. |

## Using a real LLM

The LLM Gateway picks the provider from `LLM_PROVIDER`. If the call fails (no key, timeout, wrong model id) it falls back to `mock` and records `fallback_from` in the trace.

| Provider | Environment variables |
|---|---|
| Groq | `LLM_PROVIDER=groq`, `GROQ_API_KEY`, optional `GROQ_MODEL` |
| Gemini | `LLM_PROVIDER=gemini`, `GEMINI_API_KEY`, optional `GEMINI_MODEL` |
| Ollama (local) | `LLM_PROVIDER=ollama`, optional `OLLAMA_MODEL`, `OLLAMA_URL` |

Model ids change often: set `GROQ_MODEL` / `GEMINI_MODEL` to a model your account currently lists.
LLM-as-a-Judge: `JUDGE_PROVIDER=gemini python run_evals.py --judge` (use a different provider than the generator). Prompt and bias controls: `evals/judge_prompt.md`.

## Sample corpus (`data/raw/`, all synthetic)

| File | Source type | ACL | Purpose |
|---|---|---|---|
| `policy-refund-en` | digital PDF | sales, support, legal | Tier 1 text layer |
| `contract-lease-ar-0042` | scanned contract | support, legal | p1 Tier 2; p2 low OCR confidence -> Tier 3 Vision, contains an IBAN and an injected instruction; p3 handwritten -> Review Queue |
| `contract-supply-ar-0077` | scanned contract | legal only | ACL test |
| `brochure-fiber-ar-2026` | brochure | sales, support, legal | layout OCR + image captions |

Each file is a JSON envelope holding what the OCR / Vision engine would return per page (text + confidence). Replace the three `_engine_*` functions in `rag/parsing.py` to plug in real engines.

## Code map (names match the diagrams)

| Diagram component | Module |
|---|---|
| A3 Tiered Parser, Review Queue | `rag/parsing.py` |
| A4 Chunking & Metadata Tagging | `rag/chunking.py` |
| A5 / B5 Embedding (pinned model) | `rag/embedding.py` |
| A6 / B6 Vector DB | `rag/vector_store.py` |
| Path A orchestration + sync rule | `rag/ingestion.py` |
| B3 Intent Gate | `rag/intent_gate.py` |
| B4 Input Safeguard, B8 Output Safeguard | `rag/safeguards.py` |
| B6 Retrieval + Reranking | `rag/retrieval.py` |
| B7 LLM Generation, LLM Gateway | `rag/llm_gateway.py` |
| Conversation Store, hybrid compaction, approvals | `rag/history.py` |
| Path B orchestration | `rag/pipeline.py` |
| Tool contracts, RBAC, HITL hook | `rag/tools.py` |

## Known limits of the PoC

- The hashed n-gram embedding is lexical: an English question will not find an Arabic chunk. The production model is multilingual.
- The intent gate and injection filter are rule lists; production adds a small classifier.
- The follow-up rewrite and history summary are heuristics; production uses the small model through the gateway.
- Latency printed in the trace is for the mock path and is not a performance claim.
