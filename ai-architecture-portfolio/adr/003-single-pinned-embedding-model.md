# ADR-003: One pinned embedding model; a change means a new collection and an alias switch

- Status: Accepted
- Date: December 2026
- Deciders: solution architect, DPO, engineering lead

## Context

Vectors from different models, or different versions of one model, are not comparable. A silent mismatch between ingestion and query degrades retrieval without any error.

## Decision

One multilingual embedding model for both paths. Its name and version are stored in the collection metadata; the query path refuses to start on a mismatch. A model change creates a new collection, re-embeds everything, switches an alias, and keeps the old collection for rollback.

## Alternatives rejected

- Convention only ('everyone uses the same model'): fails silently the first time one side is upgraded.
- Mixing vectors from two models in one collection during a gradual migration: scores become meaningless.

## Consequences

A model upgrade costs a full re-embed (about 1.3 h on 4 CPU workers at the assumed corpus size) and temporary double storage.
