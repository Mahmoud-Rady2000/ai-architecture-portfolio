"""A6 / B6 - Vector DB stand-in (JSON file). Same contract the Qdrant collection has in the design:
payload metadata on every point, delete-by-doc_id, ACL-filtered search, pinned model in collection metadata."""
import json
from . import config
from .embedding import cosine


class EmbeddingModelMismatch(RuntimeError):
    pass


class VectorStore:
    def __init__(self, path=None):
        self.path = path or config.VECTOR_FILE
        self.meta = {"embedding_model": dict(config.EMBED_MODEL)}
        self.points: list[dict] = []
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.meta, self.points = data["meta"], data["points"]

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"meta": self.meta, "points": self.points}, ensure_ascii=False),
                             encoding="utf-8")

    def assert_model(self, model: dict):
        """The query path refuses to start if its model differs from the one that built the collection."""
        if self.meta["embedding_model"] != model:
            raise EmbeddingModelMismatch(
                f'collection built with {self.meta["embedding_model"]}, query path uses {model}')

    def delete_by_doc_id(self, doc_id: str) -> int:
        before = len(self.points)
        self.points = [p for p in self.points if p["payload"]["doc_id"] != doc_id]
        return before - len(self.points)

    def upsert(self, chunks: list[dict], vectors: list[dict]):
        for c, v in zip(chunks, vectors):
            self.points.append({"id": c["chunk_id"], "vector": {str(k): w for k, w in v.items()}, "payload": c})

    def search(self, query_vec: dict, allowed_roles: list[str], top_k: int) -> list[dict]:
        """ACL is a hard filter applied inside the store, before scoring."""
        q = {str(k): w for k, w in query_vec.items()}
        hits = []
        for p in self.points:
            if not set(p["payload"]["acl"]) & set(allowed_roles):
                continue
            hits.append({"score": cosine(q, p["vector"]), **p["payload"]})
        hits.sort(key=lambda h: h["score"], reverse=True)
        return hits[:top_k]
