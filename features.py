import re
from typing import List, Set

import numpy as np
from thefuzz import fuzz

try:
    from nltk.corpus import stopwords
except Exception:  # pragma: no cover
    stopwords = None

_CONTRACTIONS = {
    "can't": "cannot",
    "won't": "will not",
    "n't": " not",
    "i'm": "i am",
    "it's": "it is",
    "he's": "he is",
    "she's": "she is",
    "they're": "they are",
    "we're": "we are",
    "you're": "you are",
    "that's": "that is",
    "what's": "what is",
    "where's": "where is",
    "who's": "who is",
    "how's": "how is",
    "'re": " are",
    "'ve": " have",
    "'ll": " will",
    "'d": " would",
    "'m": " am",
}

_WORD_RE = re.compile(r"\b\w+\b", flags=re.UNICODE)
_PUNCT_RE = re.compile(r"[^\w\s]")
_SPACE_RE = re.compile(r"\s+")
_FALLBACK_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "but",
    "by",
    "for",
    "if",
    "in",
    "into",
    "is",
    "it",
    "no",
    "not",
    "of",
    "on",
    "or",
    "such",
    "that",
    "the",
    "their",
    "then",
    "there",
    "these",
    "they",
    "this",
    "to",
    "was",
    "will",
    "with",
    "you",
    "your",
}


def preprocess(q: str) -> str:
    if q is None:
        return ""
    text = str(q).lower().strip()
    text = text.replace("’", "'")
    for contraction, replacement in _CONTRACTIONS.items():
        text = text.replace(contraction, replacement)
    text = _PUNCT_RE.sub(" ", text)
    text = _SPACE_RE.sub(" ", text).strip()
    return text


def _tokenize(text: str) -> List[str]:
    return _WORD_RE.findall(preprocess(text))


def _get_stop_words() -> Set[str]:
    if stopwords is None:
        return _FALLBACK_STOP_WORDS
    try:
        return set(stopwords.words("english"))
    except LookupError:
        return _FALLBACK_STOP_WORDS


def _safe_ratio(num: float, den: float) -> float:
    return float(num / den) if den else 0.0


def extract_features(q1: str, q2: str) -> np.ndarray:
    q1_clean = preprocess(q1)
    q2_clean = preprocess(q2)

    q1_words = q1_clean.split()
    q2_words = q2_clean.split()

    q1_num_word = len(str(q1).split())
    q2_num_word = len(str(q2).split())
    q1_n_words = len(q1_words)
    q2_n_words = len(q2_words)

    len_q1_chars = len(q1_clean)
    len_q2_chars = len(q2_clean)

    stop_words = _get_stop_words()
    q1_stops = sum(1 for token in q1_words if token in stop_words)
    q2_stops = sum(1 for token in q2_words if token in stop_words)
    q1_non_stops = q1_n_words - q1_stops
    q2_non_stops = q2_n_words - q2_stops

    common_word_count = len(set(q1_words).intersection(set(q2_words)))
    lengths_features = abs(q1_num_word - q2_num_word)
    avg_length_features = (q1_num_word + q2_num_word) / 2.0 if (q1_num_word + q2_num_word) else 0.0
    last_word_same = 1 if q1_words and q2_words and q1_words[-1] == q2_words[-1] else 0
    first_word_same = 1 if q1_words and q2_words and q1_words[0] == q2_words[0] else 0

    features = np.array(
        [
            len_q1_chars,
            len_q2_chars,
            len_q1_chars + len_q2_chars,
            abs(len_q1_chars - len_q2_chars),
            fuzz.ratio(q1_clean, q2_clean),
            fuzz.partial_ratio(q1_clean, q2_clean),
            fuzz.token_sort_ratio(q1_clean, q2_clean),
            fuzz.token_set_ratio(q1_clean, q2_clean),
            q1_n_words,
            q2_n_words,
            q1_stops,
            q1_non_stops,
            q2_stops,
            q2_non_stops,
            last_word_same,
            first_word_same,
            lengths_features,
            avg_length_features,
            q1_num_word,
            q2_num_word,
            common_word_count,
        ],
        dtype=np.float32,
    )
    return features
