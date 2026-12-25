# ADR-002: Tiered parsing with a page-confidence gate and Review Queue

- Status: Accepted
- Date: December 2026
- Deciders: solution architect, DPO, engineering lead

## Context

Three source types with very different parsing cost and error rates: digital PDFs (exact text layer), scanned Arabic contracts (stamps, handwriting, low resolution), image-heavy brochures (offers inside images). A wrong amount in a contract answer is worse than no answer.

## Decision

Route per page to the cheapest tier that works: T1 text-layer extraction, T2 Arabic OCR with page confidence, T3 Vision for pages below 0.85 confidence and for brochure image captions. Pages below 0.60 after the last tier go to a human Review Queue and are not indexed.

## Alternatives rejected

- OCR everything: one code path, but slow and it adds errors to clean digital text.
- Vision model on every page: simplest quality story, highest cost per page, and sends every page to an external model.
- Index everything regardless of confidence: maximises coverage and puts misread clauses into answers.

## Consequences

Some pages wait for a human; coverage (indexed vs. waiting) is reported. Thresholds are tuned on labelled pages and monitored for drift when scanners or templates change.
