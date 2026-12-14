from __future__ import annotations

import hashlib
import os

import numpy as np
from flask import Flask, render_template, request

from database import (
    get_all_questions,
    get_question_text_by_id,
    init_db,
    insert_question,
    question_exists,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")

init_db()

EMBEDDING_DIM = 384


def normalize_question(value: str) -> str:
    return " ".join(str(value).strip().split())


def build_hash_vector(text: str) -> np.ndarray:
    vector = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    for index, token in enumerate(str(text).lower().split()):
        digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
        slot = int(digest[:8], 16) % EMBEDDING_DIM
        vector[slot] += 1.0 + (index % 3) * 0.1

    norm = float(np.linalg.norm(vector))
    if norm > 0.0:
        vector /= norm
    return vector


def update_faiss_if_available(question_text: str, db_id: int) -> None:
    try:
        from faiss_indexer import add_vector_to_faiss, load_faiss_index

        index = load_faiss_index()
        vector = build_hash_vector(question_text)
        add_vector_to_faiss(index, vector, db_id)
    except Exception:
        pass


def search_related_questions(query: str, top_k: int = 10) -> list[dict]:
    """Retrieve candidates with FAISS, rerank them with XGBoost, and return top-K."""
    try:
        from faiss_indexer import search_top_candidates, sync_faiss_index_with_database
        from reranker import rerank_question_pairs

        index = sync_faiss_index_with_database(build_hash_vector, limit=50000)
        if index.ntotal == 0:
            return []

        candidates = search_top_candidates(index, build_hash_vector(query), top_k=20)
        results = []
        seen_ids = set()
        cleaned_query = normalize_question(query).lower()

        for db_id, faiss_score in candidates:
            if db_id in seen_ids:
                continue

            question_text = get_question_text_by_id(db_id)
            if not question_text:
                continue

            seen_ids.add(db_id)
            if normalize_question(question_text).lower() == cleaned_query:
                continue

            results.append({
                "id": db_id,
                "question": question_text,
                "score": faiss_score,
            })

        reranked = rerank_question_pairs(query, results)
        return reranked[:top_k]
    except Exception:
        return []


def check_duplicate_with_model(query: str) -> tuple[bool, list[dict]]:
    """Check the top 20 FAISS candidates; duplicate if any XGBoost probability passes threshold."""
    candidates = search_related_questions(query, top_k=20)
    return any(item.get("duplicate", False) for item in candidates), candidates[:10]


@app.route("/", methods=["GET", "POST"])
def index():
    message = None
    message_type = "success"
    submitted_question = ""
    related_questions = []

    if request.method == "POST":
        submitted_question = request.form.get("question", "")
        action = request.form.get("action", "submit")
        cleaned_question = normalize_question(submitted_question)

        if not cleaned_question:
            message = "Please enter a valid question before continuing."
            message_type = "error"
        elif action == "search":
            related_questions = search_related_questions(cleaned_question, top_k=10)
            if related_questions:
                message = f"Found {len(related_questions)} related questions using FAISS and XGBoost."
                message_type = "success"
            else:
                message = "No related questions found. Save more questions or rebuild the FAISS index."
                message_type = "error"
        elif question_exists(cleaned_question):
            message = "Duplicate question detected. This question already exists in the database."
            message_type = "error"
        else:
            is_model_duplicate, model_results = check_duplicate_with_model(cleaned_question)
            if is_model_duplicate:
                related_questions = model_results
                message = "Duplicate question detected by the XGBoost reranker. The question was not saved."
                message_type = "error"
            else:
                new_id = insert_question(cleaned_question)
                update_faiss_if_available(cleaned_question, new_id)
                related_questions = model_results
                message = "Question accepted and stored successfully."
                message_type = "success"
                submitted_question = ""

    questions = get_all_questions()[:10]
    return render_template(
        "index.html",
        message=message,
        message_type=message_type,
        submitted_question=submitted_question,
        related_questions=related_questions,
        questions=questions,
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
