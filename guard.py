import re

MAX_LEN = 250
AR = "\u0621-\u064A"


def _norm(s):
    s = re.sub(r"[\u064B-\u065F\u0640]", "", s)
    s = re.sub(r"[أإآ]", "ا", s)
    return s.replace("ى", "ي").replace("ة", "ه")


PROMISES = [_norm(x) for x in [
    "سيصل", "ستصل", "سيحضر", "ستحضر", "سنصل", "سنرسل", "في الطريق",
    "خلال دقائق", "بعد دقائق", "تم ابلاغ", "تم إبلاغ", "ابلغنا", "أبلغنا",
    "تم ارسال", "تم إرسال", "ارسلنا", "أرسلنا", "تم التواصل", "اتصلنا",
    "المساعدة قادمة", "اعدك", "أعدك", "اضمن",
    "لا تخف", "لا تخفي", "لا تخافي", "لا تخافوا", "لا تقلق", "لا تقلقي", "لا تقلقوا",
    "ما تخاف", "ما تخافي", "ما تقلق", "ما تقلقي",
]]

# "وصلت" alone is fine (وصلتني رسالتك). It is only a promise when help arrived.
ARRIVAL = re.compile(
    r"(?<![" + AR + r"])وصلت\s+(?:ال)?(?:مساعد|شرط|اسعاف|دفاع|فرق|قوات|سيار)"
)

INSTRUCTION_WORDS = {_norm(x) for x in [
    "خذ", "خذي", "تناول", "تناولي", "اشرب", "اشربي", "دواء", "اضغط", "اضغطي",
    "اسبرين", "أسبرين", "ركض", "اركض", "اهرب", "اقفز", "تحرك", "لا تتحرك",
]}

DIGITS = re.compile(r"[0-9\u0660-\u0669\u06F0-\u06F9]")
EMOJI = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]")
ARABIC_LETTER = re.compile(r"[\u0621-\u064A]")
LATIN_LETTER = re.compile(r"[A-Za-z]")


def _has_phrase(n, phrase):
    pat = (r"(?<![" + AR + r"])[وفبل]?" + re.escape(phrase)
           + r"(?:كم|ك|ني|نا|ه|ها)?(?![" + AR + r"])")
    return re.search(pat, n) is not None


ASKS_PLACE = [_norm(x) for x in [
    "مكان الحادث", "مكان الحاده", "مكانك", "وين انت", "اين انت", "اين تقع",
    "موقعك", "الموقع بالتحديد", "الموقع بالضبط", "عنوانك",
    "موقع محدد", "مكان محدد", "تحديد مكان", "تحديد الموقع", "موقع اكثر", "مكان اكثر",
]]

KNOWLEDGE_CLAIMS = [_norm(x) for x in [
    "ابلغت", "أبلغت", "علم المشغل", "المشغل يعرف", "المشغل عارف", "وصلت التفاصيل للمشغل",
]]


def check_reply(text, location_known=False):
    """Return (ok, reason). Reason is empty when the reply is allowed."""
    if not isinstance(text, str) or not text.strip():
        return False, "empty"
    t = text.strip()
    if len(t) > MAX_LEN:
        return False, "too long"
    if DIGITS.search(t):
        return False, "contains numbers"
    if EMOJI.search(t):
        return False, "contains emoji"
    low = t.lower()
    if "http" in low or "www." in low or ".com" in low:
        return False, "contains a link"
    if len(ARABIC_LETTER.findall(t)) < 3 * len(LATIN_LETTER.findall(t)):
        return False, "not mainly Arabic"
    if t.count("؟") + t.count("?") > 1:
        return False, "more than one question"

    n = _norm(t)
    if ARRIVAL.search(n):
        return False, "promise or status claim: help arrived"
    for k in KNOWLEDGE_CLAIMS:
        if _has_phrase(n, k):
            return False, "claims what the operator knows: " + k
    if location_known and any(a in n for a in ASKS_PLACE):
        return False, "asks for the place, but the location is already known"
    for p in PROMISES:
        if _has_phrase(n, p):
            return False, "promise or status claim: " + p
    words = set(re.findall(r"[\u0621-\u064A]+", n))
    for w in INSTRUCTION_WORDS:
        if " " in w:
            if w in n:
                return False, "instruction: " + w
        elif w in words:
            return False, "instruction: " + w
    return True, ""
