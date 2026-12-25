# ADR-001: Modular monolith with one extracted Ingestion Worker

- Status: Accepted
- Date: December 2026
- Deciders: solution architect, DPO, engineering lead

## Context

Peak online load is about 0.2 QPS with 1-2 requests in flight. Ingestion is CPU- and memory-heavy and bursty (OCR of scanned pages). One team owns the system.

## Decision

Backend Service, RAG Service modules (Intent Gate, safeguards, retrieval, generation) and the LLM Gateway ship as one App container (2 replicas for availability). The Ingestion Worker (Tiered Parser, Chunking & Metadata Tagging, Embedding Service) is a second container built from the same codebase, driven by a SQL job queue.

## Alternatives rejected

- Microservice per RAG step: adds network hops to a 4 s latency budget and six deployables for a load one process can serve.
- Single process including OCR: an upload burst would starve chat requests of CPU and memory.

## Consequences

Modules share a release cycle. Module interfaces are kept explicit so a later extraction is a deployment change. Revisit when a module needs different scaling or release cadence.
