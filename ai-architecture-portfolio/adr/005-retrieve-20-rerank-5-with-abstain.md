# ADR-005: Retrieve 20, rerank, send 5, abstain below a threshold

- Status: Accepted
- Date: December 2026
- Deciders: solution architect, DPO, engineering lead

## Context

OCR text is noisy, so the right clause is often not in the first three vector hits. Every extra chunk sent to the LLM costs tokens and can distract the answer.

## Decision

Retrieve 20 candidates with the ACL filter, rerank, send the top 5. If the best reranked score is below a tuned threshold the bot answers 'I don't know' without calling the LLM. K, N and the threshold are tuned on the golden set (recall@K, correct-abstention rate).

## Alternatives rejected

- Top-3 straight to the LLM: cheapest, misses on noisy OCR text.
- Top-20 straight to the LLM: about four times the context tokens and more distraction.
- No abstain threshold: the model answers from weak context or from memory.

## Consequences

About 350 ms of rerank latency at P95 and one more component to monitor. If the reranker is slow, the system falls back to vector order.
