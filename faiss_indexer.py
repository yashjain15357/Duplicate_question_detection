from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Tuple

import faiss
import numpy as np

from database import get_all_questions

INDEX_PATH = Path(__file__).resolve().parent / "questions.index"
EMBEDDING_DIM = 384


def _hash_embedding(text: str, dim: int = EMBEDDING_DIM) -> np.ndarray:
    vector = np.zeros(dim, dtype=np.float32)
    for index, token in enumerate(str(text).lower().split()):
        digest = __import__("hashlib").sha256(token.encode("utf-8")).hexdigest()
        slot = int(digest[:8], 16) % dim
        vector[slot] += 1.0 + (index % 3) * 0.1
    norm = float(np.linalg.norm(vector))
    if norm > 0.0:
        vector = vector / norm
    return vector


def _normalize_vector(vector: np.ndarray) -> np.ndarray:
    array = np.asarray(vector, dtype=np.float32)
    if array.ndim == 1:
        array = array.reshape(1, -1)
    faiss.normalize_L2(array)
    return array


def _create_empty_index() -> faiss.IndexIDMap:
    return faiss.IndexIDMap(faiss.IndexFlatIP(EMBEDDING_DIM))


def load_faiss_index() -> faiss.IndexIDMap:
    if INDEX_PATH.exists():
        return faiss.read_index(str(INDEX_PATH))
    return _create_empty_index()


def save_faiss_index(index: faiss.IndexIDMap) -> None:
    faiss.write_index(index, str(INDEX_PATH))


def add_vector_to_faiss(index: faiss.IndexIDMap, vector: np.ndarray, db_id: int) -> faiss.IndexIDMap:
    normalized_vector = _normalize_vector(vector)
    ids = np.asarray([db_id], dtype=np.int64)
    index.add_with_ids(normalized_vector, ids)
    save_faiss_index(index)
    return index


def search_top_candidates(index: faiss.IndexIDMap, query_vector: np.ndarray, top_k: int = 5) -> List[Tuple[int, float]]:
    if index.ntotal == 0:
        return []
    normalized_vector = _normalize_vector(query_vector)
    scores, ids = index.search(normalized_vector, top_k)
    candidates: List[Tuple[int, float]] = []
    for db_id, score in zip(ids[0].tolist(), scores[0].tolist()):
        if db_id == -1:
            continue
        candidates.append((int(db_id), float(score)))
    return candidates


def rebuild_index_from_database(embedding_fn, limit: int | None = None) -> faiss.IndexIDMap:
    index = _create_empty_index()
    all_questions = get_all_questions()
    if not all_questions:
        return index

    rows_to_index = all_questions if limit is None else all_questions[:limit]
    for db_id, question_text in rows_to_index:
        vector = embedding_fn(question_text)
        normalized_vector = _normalize_vector(vector)
        ids = np.asarray([db_id], dtype=np.int64)
        index.add_with_ids(normalized_vector, ids)
    save_faiss_index(index)
    return index


def sync_faiss_index_with_database(embedding_fn: Callable[[str], np.ndarray] | None = None, limit: int | None = 5000) -> faiss.IndexIDMap:
    embed_fn = embedding_fn or _hash_embedding
    database_questions = get_all_questions()
    index = load_faiss_index()

    if index.ntotal != len(database_questions):
        if limit is not None and len(database_questions) > limit:
            index = rebuild_index_from_database(embed_fn, limit=limit)
        else:
            index = rebuild_index_from_database(embed_fn)
    return index
