"""A5 / B5 - Embedding Service. ONE model, ONE pinned version, used by ingestion and by the query path.

PoC model: hashed character-3-gram + word bag (no downloads, works on Arabic).
Production model: a multilingual dense model (e.g. bge-m3 / multilingual-e5) behind the same `embed()`.
"""
import hashlib
import math
from . import config
from .textutil import tokens

MODEL = config.EMBED_MODEL


def _bucket(feature: str) -> int:
    return int.from_bytes(hashlib.md5(feature.encode("utf-8")).digest()[:4], "big") % MODEL["dim"]


def embed(text: str) -> dict[int, float]:
    """Sparse dict {dim_index: weight}, L2-normalised."""
    counts: dict[int, float] = {}
    for tok in tokens(text):
        feats = [f"w:{tok}"] + [f"g:{tok[i:i+3]}" for i in range(max(len(tok) - 2, 1))]
        for f in feats:
            b = _bucket(f)
            counts[b] = counts.get(b, 0.0) + 1.0
    vec = {k: 1.0 + math.log(v) for k, v in counts.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {k: v / norm for k, v in vec.items()}


def cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())
