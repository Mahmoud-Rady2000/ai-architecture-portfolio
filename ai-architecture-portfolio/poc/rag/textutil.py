"""Arabic/English normalisation and tokenisation shared by embedding, reranking and safeguards."""
import re

_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_TOKEN = re.compile(r"[\w%]+", re.UNICODE)

STOP = set("""
the a an of to in on at for and or is are was be by with from as it this that what which who how when
does do can i my our your their if not than within
في من على الى إلى عن مع هذا هذه ذلك التي الذي ما هو هي هل كم او أو ان أن إن كان قد لا لم كل بين عند حتى ثم
""".split())


def to_ascii_digits(text: str) -> str:
    return text.translate(_AR_DIGITS)


def normalize(text: str) -> str:
    text = to_ascii_digits(text)
    text = _DIACRITICS.sub("", text)
    text = re.sub("[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    return text.lower()


def _strip_prefix(tok: str) -> str:
    for p in ("وال", "بال", "كال", "فال", "لل", "ال"):
        if tok.startswith(p) and len(tok) - len(p) >= 3:
            return tok[len(p):]
    return tok


def tokens(text: str, content_only: bool = True) -> list[str]:
    out = []
    for t in _TOKEN.findall(normalize(text)):
        if content_only and (t in STOP or normalize(t) in STOP):
            continue
        out.append(_strip_prefix(t))
    return out


def n_tokens(text: str) -> int:
    """Rough token count used for chunk caps and history budgets."""
    return len(_TOKEN.findall(text))


def is_arabic(text: str) -> bool:
    ar = len(re.findall(r"[\u0600-\u06FF]", text))
    return ar > len(re.findall(r"[A-Za-z]", text))


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[\.!\?؟])\s+|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]
