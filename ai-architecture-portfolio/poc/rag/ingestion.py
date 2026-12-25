"""PATH A - Offline Ingestion Flow: A2 Object Storage -> A3 Tiered Parser -> A4 Chunking & Metadata Tagging ->
A5 Embedding Service -> A6 Vector DB, with incremental sync by doc_id + content hash."""
import hashlib
import json
from . import config, safeguards
from .parsing import parse_document
from .chunking import chunk_document
from .embedding import embed
from .vector_store import VectorStore


def _load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def run_sync(raw_dir=None, log=print) -> dict:
    raw_dir = raw_dir or config.RAW_DIR
    config.STORE_DIR.mkdir(parents=True, exist_ok=True)
    store = VectorStore()
    store.assert_model(config.EMBED_MODEL)
    manifest = _load_json(config.MANIFEST_FILE, {})
    review = [r for r in _load_json(config.REVIEW_FILE, [])]
    stats = {"new": 0, "changed": 0, "unchanged": 0, "removed": 0, "chunks": 0, "review_pages": 0}
    seen = set()

    for path in sorted(raw_dir.glob("*.json")):
        raw = path.read_bytes()
        doc = json.loads(raw)
        doc_id, digest = doc["doc_id"], hashlib.sha256(raw).hexdigest()
        seen.add(doc_id)
        prev = manifest.get(doc_id)
        if prev and prev["hash"] == digest:
            stats["unchanged"] += 1
            log(f"  = {doc_id}: unchanged, skipped (no OCR, no embedding cost)")
            continue
        version = (prev["version"] + 1) if prev else 1
        if prev:
            n = store.delete_by_doc_id(doc_id)
            stats["changed"] += 1
            log(f"  ~ {doc_id}: hash changed -> deleted {n} old vectors, re-ingesting as v{version}")
        else:
            stats["new"] += 1
        review = [r for r in review if r["doc_id"] != doc_id]

        pages, to_review = parse_document(doc)
        for p in pages:  # indirect prompt injection: strip instruction-like sentences before indexing
            p["text"], removed = safeguards.strip_injected_instructions(p["text"])
            if removed:
                log(f"  ! {doc_id} p{p['page']}: removed {removed} instruction-like sentence(s) from document text")
        chunks = chunk_document(doc, pages, version)
        store.upsert(chunks, [embed(c["text"]) for c in chunks])
        review.extend(to_review)
        manifest[doc_id] = {"hash": digest, "version": version, "file": path.name}
        stats["chunks"] += len(chunks)
        stats["review_pages"] += len(to_review)
        tiers = ", ".join(f"p{p['page']}:{p['tier']}({p['confidence']})" for p in pages)
        log(f"  + {doc_id} v{version}: {len(chunks)} chunks | {tiers}")
        for r in to_review:
            log(f"  ? {doc_id} p{r['page']}: confidence {r['confidence']} -> Review Queue, not indexed")

    for doc_id in [d for d in manifest if d not in seen]:   # file withdrawn -> immediate delete
        n = store.delete_by_doc_id(doc_id)
        review = [r for r in review if r["doc_id"] != doc_id]
        del manifest[doc_id]
        stats["removed"] += 1
        log(f"  - {doc_id}: file removed -> deleted {n} vectors")

    store.save()
    config.MANIFEST_FILE.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    config.REVIEW_FILE.write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8")
    return stats
