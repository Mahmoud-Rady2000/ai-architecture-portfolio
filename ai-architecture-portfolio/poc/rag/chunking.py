"""A4 - Chunking & Metadata Tagging: clause/paragraph chunks with a size cap, fixed-window fallback."""
import re
from . import config
from .textutil import n_tokens, is_arabic

# A new clause starts at "البند ..." (Arabic contracts), "1." style numbering, or a blank line.
_CLAUSE_START = re.compile(r"(?m)^(?=\s*(?:البند\s|المادة\s|\d+[\.\)]\s))")


def _fixed_window(text: str):
    words = text.split()
    step = config.CHUNK_MAX_TOKENS - config.CHUNK_OVERLAP
    for i in range(0, len(words), step):
        yield " ".join(words[i:i + config.CHUNK_MAX_TOKENS])
        if i + config.CHUNK_MAX_TOKENS >= len(words):
            break


def split_page(text: str) -> list[str]:
    parts = [p.strip() for block in re.split(r"\n\s*\n", text) for p in _CLAUSE_START.split(block)]
    parts = [p for p in parts if p]
    out = []
    for p in parts:
        if n_tokens(p) <= config.CHUNK_MAX_TOKENS:
            out.append(p)
        else:                      # OCR returned no usable structure -> fixed window
            out.extend(_fixed_window(p))
    return out


def chunk_document(doc: dict, parsed_pages: list[dict], version: int) -> list[dict]:
    chunks = []
    for page in parsed_pages:
        for i, text in enumerate(split_page(page["text"])):
            chunks.append({
                "chunk_id": f'{doc["doc_id"]}:v{version}:p{page["page"]}:c{i}',
                "doc_id": doc["doc_id"], "version": version, "title": doc.get("title", ""),
                "page": page["page"], "lang": "ar" if is_arabic(text) else "en",
                "source_type": doc["source_type"], "acl": doc["acl"],
                "parse_tier": page["tier"], "ocr_confidence": page["confidence"],
                "text": text,
            })
    return chunks
