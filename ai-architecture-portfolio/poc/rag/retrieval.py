"""B5 Query Embedding + B6 Top-K Retrieval + Reranking (retrieve 20 -> rerank -> keep 5)."""
from . import config
from .embedding import embed
from .textutil import tokens, normalize


def _coverage(query: str, text: str) -> float:
    """Share of the query's content tokens that appear in the chunk (stand-in for a cross-encoder)."""
    q = [t for t in tokens(query) if len(t) > 1]
    if not q:
        return 0.0
    body = normalize(text)
    return sum(t in body for t in q) / len(q)


def retrieve(store, query: str, roles: list[str]) -> list[dict]:
    candidates = store.search(embed(query), roles, config.TOP_K)
    for c in candidates:
        c["rerank_score"] = round(0.5 * c["score"] + 0.5 * _coverage(query, c["text"]), 4)
    candidates.sort(key=lambda c: c["rerank_score"], reverse=True)
    return candidates[:config.TOP_N]
