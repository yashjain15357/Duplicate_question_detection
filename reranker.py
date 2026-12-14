from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np

from features import extract_features

MODEL_PATH = Path(__file__).resolve().parent / "xgbmodel.pkl"
ASSETS_PATH = Path(__file__).resolve().parent / "preprocessing_assets.pkl"
DEFAULT_THRESHOLD = 0.75
_model = None
_assets = None


def load_assets():
    global _assets
    if _assets is None:
        _assets = joblib.load(ASSETS_PATH)
    return _assets


def sentence_to_vec(sentence: str, word_vectors) -> np.ndarray:
    words = [str(word).lower() for word in str(sentence).split() if str(word).lower() in word_vectors]
    if not words:
        return np.zeros(word_vectors.vector_size, dtype=np.float32)
    return np.mean([word_vectors[word] for word in words], axis=0).astype(np.float32)


def load_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            return None
        try:
            candidate = joblib.load(MODEL_PATH)
            if getattr(candidate, "n_features_in_", None) == 621:
                _model = candidate
        except Exception:
            _model = None
    return _model


def rerank_question_pairs(query: str, candidates: list[dict], threshold: float = DEFAULT_THRESHOLD) -> list[dict]:
    model = load_model()
    if model is None:
        return []

    assets = load_assets()
    wv = assets["wv"]
    reranked = []

    for candidate in candidates:
        q1_vec = sentence_to_vec(query, wv)
        q2_vec = sentence_to_vec(candidate["question"], wv)
        engineered = extract_features(query, candidate["question"])
        features = np.concatenate([q1_vec, q2_vec, engineered]).reshape(1, -1)

        probability = float(model.predict_proba(features)[0][1])
        reranked.append({
            **candidate,
            "duplicate_probability": probability,
            "duplicate": probability >= threshold,
        })

    reranked.sort(key=lambda item: item["duplicate_probability"], reverse=True)
    return reranked


def has_duplicate(query: str, candidates: list[dict], threshold: float = DEFAULT_THRESHOLD) -> tuple[bool, list[dict]]:
    reranked = rerank_question_pairs(query, candidates, threshold)
    return any(item["duplicate"] for item in reranked), reranked
