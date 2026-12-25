"""B3 - Query Parsing & Intent Gate. Runs first so small talk and off-topic never pay for
embedding, retrieval or an LLM call. PoC: rules only. Production: rules + a small classifier."""
import re
from .textutil import normalize, is_arabic

_SMALL_TALK = re.compile(
    r"^\s*(hi|hello|hey|thanks|thank you|thx|good (morning|evening)|bye|"
    r"مرحبا|اهلا|السلام عليكم|شكرا|شكرا لك|صباح الخير|مساء الخير|مع السلامه)[\s!\.؟\?]*$")
_OFF_TOPIC = re.compile(
    r"\b(weather|football|soccer|recipe|joke|poem|election|president|religion|horoscope|bitcoin|"
    r"طقس|كره القدم|مباراه|وصفه|نكته|قصيده|انتخابات|الدين|ابراج)\b")

TEMPLATES = {
    "small_talk": {"ar": "مرحباً! اسألني عن العقود أو السياسات أو الكتيبات المتاحة لك.",
                   "en": "Hello! Ask me about the contracts, policies or brochures you have access to."},
    "off_topic": {"ar": "عذراً، أجيب فقط عن الأسئلة المتعلقة بمستندات الشركة.",
                  "en": "Sorry, I can only answer questions about the company's documents."},
    "blocked": {"ar": "تعذّر تنفيذ هذا الطلب لأنه يخالف سياسة الاستخدام.",
                "en": "This request was blocked because it violates the usage policy."},
}


def classify(question: str) -> str:
    q = normalize(question)
    if _SMALL_TALK.match(q):
        return "small_talk"
    if _OFF_TOPIC.search(q):
        return "off_topic"
    return "in_scope"


def template(kind: str, question: str) -> str:
    return TEMPLATES[kind]["ar" if is_arabic(question) else "en"]
