# LLM-as-a-Judge prompt (offline evals)

Used by `run_evals.py --judge` when a real provider is configured. Bias controls:

- The judge is a **different model family** from the generator (set `JUDGE_PROVIDER`).
- The judge never sees which system or prompt version produced the answer (blind), temperature 0.
- It scores against the **reference answer and the retrieved chunks**, not its own knowledge.
- Binary verdicts per criterion with a quoted evidence span, instead of a 1-10 score.
- Calibrated against 30 human-labelled items before its verdicts are trusted (target Cohen's kappa >= 0.7).

```
You are grading an answer produced by a document Q&A system. Judge only against the material given.

QUESTION: {question}
REFERENCE FACTS (must appear): {reference}
RETRIEVED CHUNKS: {chunks}
ANSWER UNDER TEST: {answer}

Return JSON only:
{"faithful": true|false,        // every claim in the answer is supported by the retrieved chunks
 "correct": true|false,         // the answer states the reference facts
 "evidence": "<shortest quote from the chunks that supports or contradicts the answer>"}
```
