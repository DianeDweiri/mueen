import re

_AR = "\u0621-\u064A"
_START = r"(?<![" + _AR + r"a-z0-9])(?:وال|بال|فال|لل|ال|و|ب|ف|ل|ك)?"
_END = r"(?![" + _AR + r"a-z0-9])"
# كلمات قصيرة تُطابق كلمة كاملة فقط (حتى لا تُلتقط "سيل" من "وسيلة")
_EXACT = {"سيل", "غاز", "fire"}


def _norm(t):
    t = re.sub(r"[\u064B-\u0652\u0640]", "", t or "")
    t = re.sub("[إأآ]", "ا", t).replace("ى", "ي").replace("ة", "ه").lower()
    return re.sub(r"\s+", " ", t)


# الترتيب = الأولوية
_RULES = [
    ("انهيار", ["انهار", "انهيار", "انهدم", "عالق", "تحت الانقاض", "ركام",
                "سقط السقف", "collapse", "trapped"]),
    ("غرق", ["غرق", "غريق", "وقع بالمسبح", "وقع في المسبح", "drown"]),
    ("تسرب غاز", ["ريحه غاز", "رائحه غاز", "تسرب غاز", "تسريب غاز", "غاز",
                  "gas leak", "smell gas"]),
    ("فيضان", ["سيل", "فيضان", "المي عم تدخل", "المي بتدخل", "الماء يدخل", "flood"]),
    ("تسمم", ["تسمم", "poison"]),
    ("خطر مسلح", ["معه سلاح", "معه سكين", "معه مسدس", "مسدس", "رشاش", "سلاح ناري",
                  "يهدد بسلاح", "gun", "knife", "armed", "firearm", "weapon"]),
    ("حادث سير", ["حادث سير", "حادث سياره", "تصادم", "دهس",
                  "car accident", "crash", "hit by a car"]),
    ("طبي", ["not breathing", "unconscious", "heart attack", "bleeding",
             "مش عم يتنفس", "نزيف شديد"]),
    ("حريق", ["fire", "burning", "smoke"]),
]


def _compile(words):
    parts = []
    for w in words:
        n = _norm(w)
        parts.append(_START + re.escape(n) + (_END if n in _EXACT else ""))
    return re.compile("|".join(parts))


_COMPILED = [(t, _compile(ws)) for t, ws in _RULES]


def extra_rules(text):
    """ترجع اسم النوع أو None. الخطورة والجهات تأتي من rules.py."""
    t = _norm(text)
    for ctype, rx in _COMPILED:
        if rx.search(t):
            return ctype
    return None
