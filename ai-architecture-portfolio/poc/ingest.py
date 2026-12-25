"""Run PATH A (offline ingestion). Usage: python ingest.py [--reset]"""
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")
from rag import config
from rag.ingestion import run_sync

if __name__ == "__main__":
    if "--reset" in sys.argv and config.STORE_DIR.exists():
        shutil.rmtree(config.STORE_DIR)
    print(f"Sync {config.RAW_DIR} -> {config.VECTOR_FILE}")
    stats = run_sync()
    print("Summary:", stats)
