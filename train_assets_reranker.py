from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

from features import extract_features

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "train.csv"
ASSETS_PATH = ROOT / "preprocessing_assets.pkl"
MODEL_PATH = ROOT / "xgbmodel.pkl"


def sentence_to_vec(sentence: str, word_vectors) -> np.ndarray:
    words = [str(word).lower() for word in str(sentence).split() if str(word).lower() in word_vectors]
    if not words:
        return np.zeros(word_vectors.vector_size, dtype=np.float32)
    return np.mean([word_vectors[word] for word in words], axis=0).astype(np.float32)


def main() -> None:
    assets = joblib.load(ASSETS_PATH)
    wv = assets["wv"]

    df = pd.read_csv(DATA_PATH)
    df = df[["question1", "question2", "is_duplicate"]].dropna()

    non_duplicate = df[df["is_duplicate"] == 0]
    duplicate = df[df["is_duplicate"] == 1]
    sample_size = min(len(non_duplicate), len(duplicate), 50000)

    balanced = pd.concat([
        non_duplicate.sample(n=sample_size, random_state=42),
        duplicate.sample(n=sample_size, random_state=42),
    ]).sample(frac=1, random_state=42).reset_index(drop=True)

    feature_rows = []
    labels = []

    for row in balanced.itertuples(index=False):
        q1_vec = sentence_to_vec(row.question1, wv)
        q2_vec = sentence_to_vec(row.question2, wv)
        engineered = extract_features(row.question1, row.question2)
        feature_rows.append(np.concatenate([q1_vec, q2_vec, engineered]))
        labels.append(int(row.is_duplicate))

    x = np.vstack(feature_rows).astype(np.float32)
    y = np.asarray(labels, dtype=np.int32)

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    model = XGBClassifier(
        n_estimators=200,
        learning_rate=0.1,
        max_depth=6,
        subsample=0.8,
        colsample_bytree=0.8,
        n_jobs=-1,
        random_state=42,
        eval_metric="logloss",
    )
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    print(classification_report(y_test, predictions))

    backup = MODEL_PATH.with_name("xgbmodel.corrupted-backup.pkl")
    if MODEL_PATH.exists() and not backup.exists():
        MODEL_PATH.rename(backup)

    joblib.dump(model, MODEL_PATH)
    print(f"Saved 621-feature model: {MODEL_PATH}")
    print(f"Feature count: {model.n_features_in_}")


if __name__ == "__main__":
    main()
