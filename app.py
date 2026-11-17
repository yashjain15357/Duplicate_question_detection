from __future__ import annotations

import hashlib
import os

import numpy as np
from flask import Flask, render_template, request

from database import get_all_questions, init_db, insert_question, question_exists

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


@app.route("/", methods=["GET", "POST"])
def index():
    message = None
    message_type = "success"
    submitted_question = ""

    if request.method == "POST":
        submitted_question = request.form.get("question", "")
        cleaned_question = normalize_question(submitted_question)

        if not cleaned_question:
            message = "Please enter a valid question before submitting."
            message_type = "error"
        elif question_exists(cleaned_question):
            message = "Duplicate question detected. This question already exists in the database."
            message_type = "error"
        else:
            new_id = insert_question(cleaned_question)
            update_faiss_if_available(cleaned_question, new_id)
            message = "Question accepted and stored successfully."
            message_type = "success"
            submitted_question = ""

    questions = get_all_questions()[:10]
    return render_template(
        "index.html",
        message=message,
        message_type=message_type,
        submitted_question=submitted_question,
        questions=questions,
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
