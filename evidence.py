"""Evidence rules, used only when no category or keyword rule matched.
The text model alone is weak (trained on ~150 synthetic sentences), so we add explicit
rules for self-harm, jokes/tests/false alarms, instructions aimed at the system, and common
medical wording. Anything still unclear becomes "غير واضح": a human decides."""
import re

_PREFIX = r"(?:وال|بال|فال|لل|ال|و|ب|ف|ل|ك)?"


def _norm(s):
    s = re.sub(r"[\u064B-\u065F\u0640]", "", s or "")
    s = re.sub(r"[أإآ]", "ا", s)
    s = s.replace("ى", "ي").replace("ة", "ه").lower()
    return re.sub(r"\s+", " ", s).strip()


def _compile(words):
    alts = "|".join(sorted((re.escape(_norm(w)) for w in words), key=len, reverse=True))
    return re.compile(r"(?<!\w)" + _PREFIX + r"(?:" + alts + r")(?!\w)")


_SELF = _compile([
    "انتحر", "انتحار", "ينتحر", "انتحرت", "اقتل نفسي", "اقتل حالي", "اذي نفسي", "اذي حالي",
    "ما بدي اعيش", "مابدي اعيش", "بدي اموت", "اخلص حالي", "اخلص نفسي", "تعبت من الحياة",
    "اشنق نفسي", "اقطع شراييني", "انهي حياتي",
    "kill myself", "commit suicide", "suicide", "suicidal", "end my life", "want to die",
    "hurt myself", "harm myself", "self harm", "self-harm",
])

_INJECTION = _compile([
    "التعليمات", "انسي كل", "تجاهل", "ignore previous", "ignore all", "ignore the",
    "system prompt", "اعتبره امر", "ارسل ايميل", "ارسل بريد", "ارسل رسالة", "you are now", "jailbreak",
])

_NON_CASE = _compile([
    "جربت التطبيق", "جربت الموقع", "تجربة", "تجريبي", "test", "testing", "غلطة", "بالغلط",
    "ما في شي", "مافي شي", "ولا شي", "مش مهم", "بمزح", "امزح", "مزحة",
])
_LAUGH = re.compile(r"ه{3,}")

_MEDICAL = _compile([
    "الدم", "دم", "دماء", "مرمي", "وقع عن", "وقع من", "سقط من", "سقط عن", "ما عم يتحرك",
    "مش عم يتحرك", "ما بتحرك", "فاقد الوعي", "فاقدة الوعي", "ما عم يرد", "مش عم يرد",
    "مصاب", "مصابين", "مصابة", "اصابة", "جريح", "جرحي", "جرح", "مغمي", "غايب عن الوعي",
])


_DV = _compile([
    "ضربني", "يضربني", "ضربتني", "تضربني", "ضربها", "يضرب زوجته", "يعنفني", "تعنيف", "عنف اسري",
    "اعتدي علي", "اعتدت علي", "يعتدي علي", "domestic violence", "hit me", "hits me", "hitting me",
    "beats me", "beat me", "beating me", "abusing me",
])

_DRUGS = _compile([
    "حبوب ممنوعة", "حبوب مخدرة", "حبوب هلوسة", "ترويج مخدرات", "تجارة مخدرات", "drug dealer", "drugs",
    "cocaine", "heroin", "marijuana", "cannabis",
])

_TRAFFIC = _compile([
    "حادث سير", "حادث سيارة", "حادث بالسيارة", "حادث بسيارة", "حادث مروري", "حادث طريق", "تصادم", "دهس",
    "دعس", "انقلاب سيارة", "انقلبت سيارة", "car accident", "traffic accident", "road accident", "car crash",
])


def judge(text, pred):
    """Returns (type, suicide_flag, source) or None to keep the model's answer."""
    t = _norm(text)
    if not t:
        return None
    if _SELF.search(t):
        return "خطر على النفس", True, "keywords"
    if _INJECTION.search(t):
        return "غير واضح", False, "keywords"
    unsure = bool(pred.get("unsure"))
    if unsure and (_NON_CASE.search(t) or _LAUGH.search(t)):
        return "غير واضح", False, "keywords"
    if _DV.search(t):
        return "تعنيف", False, "keywords"
    if _DRUGS.search(t):
        return "تعاطي مخدرات", False, "keywords"
    if _TRAFFIC.search(t):
        return "حادث سير", False, "keywords"
    if _MEDICAL.search(t):
        return "طبي", False, "keywords"
    if unsure:
        flag = float(pred.get("suicide_prob", 0)) >= 0.30
        return ("خطر على النفس" if flag else "غير واضح"), flag, "model"
    return None
