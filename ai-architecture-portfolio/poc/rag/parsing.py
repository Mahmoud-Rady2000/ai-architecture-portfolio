"""A3 - Tiered Parser.

Tier 1  text-layer extraction (digital PDFs)            - free, exact
Tier 2  Arabic OCR (scanned contracts, brochure text)   - CPU, page confidence
Tier 3  Vision model (low-confidence pages, brochure images/captions) - most expensive
Gate    page confidence < REVIEW_CONF after the last tier -> Review Queue, never indexed

The three engines are MOCKED: each raw file in data/raw is a JSON envelope that already contains what
the engine would return for every page. Replace the three `_engine_*` functions with real calls
(pdfplumber / Tesseract-ara or PaddleOCR / a vision LLM through the LLM Gateway) and nothing else changes.
"""
from . import config


def _engine_text_layer(page: dict):
    t = page.get("text_layer")
    return (t, 1.0) if t else (None, 0.0)


def _engine_arabic_ocr(page: dict):
    o = page.get("ocr") or {}
    return o.get("text"), float(o.get("confidence", 0.0))


def _engine_vision(page: dict):
    v = page.get("vision") or {}
    return v.get("text"), float(v.get("confidence", 0.0))


def parse_document(doc: dict):
    """Returns (parsed_pages, review_items). Each parsed page: {page, text, tier, confidence}."""
    parsed, review = [], []
    for page in doc["pages"]:
        no = page["page"]
        text, conf, tier = None, 0.0, None
        if doc["source_type"] == "digital_pdf":
            text, conf = _engine_text_layer(page)
            tier = "T1-text-layer"
        if not text:
            text, conf = _engine_arabic_ocr(page)
            tier = "T2-arabic-ocr"
            needs_vision = conf < config.OCR_ESCALATE_CONF or doc["source_type"] == "brochure"
            if needs_vision and page.get("vision"):
                v_text, v_conf = _engine_vision(page)
                if doc["source_type"] == "brochure" and conf >= config.OCR_ESCALATE_CONF:
                    # layout OCR text is good; vision only adds image captions
                    text, conf, tier = f"{text}\n{v_text}", min(conf, v_conf), "T2+T3-ocr+captions"
                elif v_conf > conf:
                    text, conf, tier = v_text, v_conf, "T3-vision"
        if not text or conf < config.REVIEW_CONF:
            review.append({"doc_id": doc["doc_id"], "page": no, "confidence": round(conf, 2),
                           "last_tier": tier, "reason": "below review threshold - not indexed"})
            continue
        parsed.append({"page": no, "text": text, "tier": tier, "confidence": round(conf, 2)})
    return parsed, review
