"""Central config. Component names match the C1/C2/C3 diagrams."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"            # stands in for Object Storage (raw files)
STORE_DIR = Path(os.environ.get("POC_STORE_DIR", ROOT / ".store"))
VECTOR_FILE = STORE_DIR / "vector_db.json"       # stands in for Vector DB (Qdrant)
MANIFEST_FILE = STORE_DIR / "sync_manifest.json" # doc_id -> content hash + version
REVIEW_FILE = STORE_DIR / "review_queue.json"    # stands in for the Review Queue (HITL)
SQLITE_FILE = STORE_DIR / "conversations.db"     # stands in for Conversation Store (PostgreSQL)

# Pinned embedding model: stored in the collection metadata and checked on every query start.
EMBED_MODEL = {"name": "hash-char-ngram", "version": "1.0", "dim": 2048} #e5 large fits well 

# Tiered parsing thresholds (page-level confidence, 0..1)
OCR_ESCALATE_CONF = 0.85   # below this, a Tier-2 OCR page escalates to Tier-3 Vision
REVIEW_CONF = 0.60         # below this after the last tier, the page goes to human review, not the index

# Chunking
CHUNK_MAX_TOKENS = 120     # production value: ~400. Kept small because the sample corpus is tiny.
CHUNK_OVERLAP = 15

# Retrieval
TOP_K = 20                 # candidates from the Vector DB
TOP_N = 5                  # chunks sent to the LLM after reranking
MIN_SCORE = 0.42           # below this the bot answers "I don't know"

# History (hybrid compaction)
KEEP_LAST_MESSAGES = 4     # verbatim window
COMPACT_OVER_TOKENS = 150  # production value: ~1,500

ABSTAIN = {
    "ar": "لا أعرف بناءً على المستندات المتاحة. يمكنك تصعيد السؤال إلى المشرف.",
    "en": "I don't know based on the available documents. You can escalate this to a supervisor.",
}
