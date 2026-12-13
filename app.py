from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from database import (
    DuplicateQuestionError,
    check_db_connection,
    get_recent_questions,
    insert_question,
    question_exists,
)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")


def normalize_question(value: str) -> str:
    return " ".join(str(value).strip().split())


@app.route("/health", methods=["GET"])
def health():
    try:
        check_db_connection()
        return jsonify({"status": "ok"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500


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
            try:
                insert_question(cleaned_question)
                message = "Question accepted and stored successfully."
                message_type = "success"
                submitted_question = ""
            except DuplicateQuestionError:
                message = "Duplicate question detected. This question already exists in the database."
                message_type = "error"

    questions = get_recent_questions(10)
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
