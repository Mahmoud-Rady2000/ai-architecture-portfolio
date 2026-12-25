# ADR-004: LLM Gateway is the only path to any model

- Status: Accepted
- Date: December 2026
- Deciders: solution architect, DPO, engineering lead

## Context

The system needs generation, query rewriting, vision captions and an eval judge. Providers, prices and model ids change; PDPL may require that some documents never leave the region.

## Decision

Every model call goes through one LLM Gateway module with a single request/response shape, model aliases (answer, rewrite, judge, vision), a fallback chain (primary, fallback, extractive), timeouts, per-user token budgets and cost accounting. Day 1 uses a hosted API under no-retention terms with PII-masked prompts; an in-region or self-hosted model is a configuration change.

## Alternatives rejected

- Provider SDK calls inside each module: fastest to write, makes fallback, cost tracking and residency a multi-file change.
- Self-hosting a GPU model from Day 1: solves residency up front, at a fixed GPU cost for 1-2 concurrent requests.

## Consequences

One more module to own and test. In return, provider outages, price changes and residency decisions are handled in one place, and Round-2 agents reuse the same entry point.
