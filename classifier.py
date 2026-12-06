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


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "train":
        train()
    else:
        print(predict("في حدا بحاول يفتح الباب وانا لحالي بالبيت"))
