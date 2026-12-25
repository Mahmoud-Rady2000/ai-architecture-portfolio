# ai-architecture-portfolio (Capstone Project)

**AI Architecture Design - Capstone Project** (MLOps MENA Academy, instructor: Eng. Sameh Amin)
**Domain:** Arabic Scanned-Document & Brochure Q&A - digital PDFs, scanned Arabic contracts and image-heavy brochures, with tiered OCR / Vision parsing and PDPL / privacy controls.
**Author:** Mohamed I. Mohamed

> **Demo video (3-5 min):** `Sorry for didn't have enough time to do it`

## Deliverables

| Deliverable | Path |
|---|---|
| Architecture Document (Sections A-E, 7 pages) | [`capstone/architecture-document.pdf`](capstone/architecture-document.pdf) |
| Walkthrough Slide Deck (10 slides) | [`capstone/walkthrough-slides.pdf`](capstone/walkthrough-slides.pdf) |
| C1 System Context | [`diagrams/c1-context.drawio`](diagrams/c1-context.drawio) · [PNG](diagrams/c1-context.png) · [SVG](diagrams/c1-context.svg) |
| C2 Service Deployment | [`diagrams/c2-deployment.drawio`](diagrams/c2-deployment.drawio) · [PNG](diagrams/c2-deployment.png) · [SVG](diagrams/c2-deployment.svg) |
| C3 Dual-Path (Offline Ingestion vs. Online Inference) | [`diagrams/c3-dual-path.drawio`](diagrams/c3-dual-path.drawio) · [PNG](diagrams/c3-dual-path.png) · [SVG](diagrams/c3-dual-path.svg) |
| Architecture Decision Records | [`adr/`](adr/) |
| Runnable PoC + 10 eval cases | [`poc/`](poc/) |

## Where each rubric item is answered

| Rubric item | Document section | Also in |
|---|---|---|
| Framing, Governance & ADRs (15) | Section A | `adr/` |
| Architecture & C4 Diagrams (20) | Section B | `diagrams/` |
| Data, Context & Capacity Sizing (20) | Section C | `poc/rag/chunking.py`, `ingestion.py`, `history.py` |
| Security, Evals & Feedback Loop (20) | Section D | `poc/rag/safeguards.py`, `poc/run_evals.py`, `poc/evals/` |
| Agentic-Ready Extension Hooks (10) | Section E | `poc/rag/tools.py`, `llm_gateway.py` |
| Runnable PoC & Demo Video (15) | PoC note at the end of Section E | `poc/`, video link above |

## The architecture in one picture

![C3 Dual-Path view](diagrams/c3-dual-path.png)

Component names are identical in C1, C2, C3 and in the PoC code.

## Run the PoC (Python 3.9+, no installs, works offline)

```bash
cd poc
python ingest.py --reset        # Path A: tiered parsing -> chunks -> vectors (run it twice to see the hash-based skip)
python run_evals.py             # 10 golden cases + 6 component checks + release gate (exit code 0/1)
python web.py                   # demo UI at http://localhost:8000 (shows Arabic right-to-left)
python chat.py --role support   # same pipeline in the terminal
```

Optional real LLM instead of the offline extractive mock (see [`poc/README.md`](poc/README.md)):

```bash
export LLM_PROVIDER=groq GROQ_API_KEY=...      # or gemini / ollama
```

## What is real and what is mocked in the PoC

Real: tiered routing with confidence gate and Review Queue, clause chunking with metadata, incremental sync by `doc_id` + content hash, pinned-model check, ACL-filtered retrieval, rerank and abstain, input and output safeguards (injection, PII masking, grounding and citation check), SQL history with hybrid compaction, LLM Gateway with fallback, tool contracts with RBAC and a human-approval hook, eval runner with a release gate.

Mocked on purpose (each behind one function, so it can be swapped): the OCR and Vision engines (their per-page text and confidence are fixtures in `poc/data/raw/`), the embedding model (hashed character n-grams instead of a multilingual dense model), and the default LLM (extractive). All sample documents, names and numbers are synthetic.
