import re
import sys
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

CSV_PATH = "reports_v3.csv"
TYPE_MODEL_PATH = "type_model.joblib"
SUICIDE_MODEL_PATH = "suicide_model.joblib"

UNSURE_THRESHOLD = 0.45
SUICIDE_THRESHOLD = 0.20

def make_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5))),
        ("clf", LogisticRegression(max_iter=1000)),
    ])

def train():
    df = pd.read_csv(CSV_PATH).dropna(subset=["text", "type", "suicide_risk"])
    texts = df["text"].astype(str)

    type_model = make_pipeline()
    type_model.fit(texts, df["type"])

    suicide_model = make_pipeline()
    suicide_model.fit(texts, df["suicide_risk"].astype(int))

    joblib.dump(type_model, TYPE_MODEL_PATH)
    joblib.dump(suicide_model, SUICIDE_MODEL_PATH)
    print("Trained on", len(df), "reports and saved both models.")


_type_model = None
_suicide_model = None

def _load():
    global _type_model, _suicide_model
    if _type_model is None:
        _type_model = joblib.load(TYPE_MODEL_PATH)
        _suicide_model = joblib.load(SUICIDE_MODEL_PATH)

def predict(text: str) -> dict:
    _load()
    probs = _type_model.predict_proba([text])[0]
    best = probs.argmax()
    confidence = float(probs[best])

    suicide_classes = list(_suicide_model.classes_)
    suicide_prob = float(
        _suicide_model.predict_proba([text])[0][suicide_classes.index(1)]
    )

    return {
        "type": str(_type_model.classes_[best]),
        "confidence": confidence,
        "suicide_prob": suicide_prob,
        "unsure": confidence < UNSURE_THRESHOLD,
        "suicide_flag": suicide_prob >= SUICIDE_THRESHOLD,
    }


def _norm(s):
    s = re.sub(r"[\u064B-\u065F\u0640]", "", s)
    s = re.sub(r"[أإآ]", "ا", s)
    return s.replace("ى", "ي").replace("ة", "ه")


_KEYWORDS = [
    ("حريق", ["حريق", "حرائق", "نار", "دخان", "اشتعال", "اشتعلت", "ولعت", "مولعه", "لهب", "يحترق", "احترق", "احتراق"]),
    ("طبي", ["اغماء", "اغمي", "مغمي", "نزيف", "ينزف", "نزف", "جلطه", "سكته", "اختناق", "اختنق", "اسعاف", "غيبوبه", "تشنج"]),
    ("تهديد", ["تهديد", "يهدد", "هدد", "هددني", "يهددني", "تهددني"]),
    ("سرقة/اقتحام", ["سرقه", "سرق", "سرقوا", "سارق", "حرامي", "حراميه", "لص", "لصوص", "اقتحام", "اقتحم", "اقتحموا"]),
    ("حادث سير", ["تصادم", "اصطدم", "تصادمت", "دعس", "دهس", "انقلب", "انقلبت"]),
    ("مشاجرة", ["مشاجره", "مضاربه", "عركه", "طوشه", "تضارب", "تضاربوا", "تعاركوا"]),
    ("تعاطي مخدرات", ["مخدرات", "مخدر", "حشيش", "كبتاغون", "يتعاطى", "تعاطي", "هيروين", "كريستال"]),
]
KEYWORD_SETS = [(t, {_norm(w) for w in ws}) for t, ws in _KEYWORDS]


def _variants(tok):
    out = {tok}
    for p in ("وال", "بال", "فال", "لل", "ال", "و", "ب", "ف", "ل"):
        if tok.startswith(p) and len(tok) - len(p) >= 2:
            out.add(tok[len(p):])
    return out


def keyword_type(text):
    tokens = set()
    for t in re.findall(r"[\u0621-\u064A]+", _norm(text or "")):
        tokens |= _variants(t)
    for type_name, words in KEYWORD_SETS:
        if tokens & words:
            return type_name
    return None


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "train":
        train()
    else:
        print(predict("في حدا بحاول يفتح الباب وانا لحالي بالبيت"))
        print(keyword_type("في حريق كبير"))