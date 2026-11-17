import csv
import sqlite3
import os
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple, Union
import psycopg2
from psycopg2.extras import RealDictCursor

DB_PATH = Path(__file__).resolve().parent / "questions.db"
DATA_FOLDERS = [
    Path(__file__).resolve().parent / "data",
    Path(__file__).resolve().parent.parent / "data",
]
QUESTION_COLUMNS = (
    "question1",
    "question2",
    "question",
    "question_text",
    "text",
    "Question",
    "Question1",
    "Question2",
)

# Database configuration
USE_POSTGRES = os.getenv("USE_POSTGRES", "False").lower() == "true"
DATABASE_URL = os.getenv("DATABASE_URL")


def _get_connection() -> Union[sqlite3.Connection, psycopg2.extensions.connection]:
    if USE_POSTGRES and DATABASE_URL:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    else:
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row
        return connection


def init_db() -> None:
    if USE_POSTGRES and DATABASE_URL:
        with _get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id SERIAL PRIMARY KEY,
                    question_text TEXT NOT NULL
                )
                """
            )
            connection.commit()
    else:
        with _get_connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_text TEXT NOT NULL
                )
                """
            )
            connection.commit()


def insert_question(text: str) -> int:
    init_db()
    with _get_connection() as connection:
        if USE_POSTGRES and DATABASE_URL:
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO questions (question_text) VALUES (%s) RETURNING id",
                (text.strip(),),
            )
            connection.commit()
            return int(cursor.fetchone()[0])
        else:
            cursor = connection.execute(
                "INSERT INTO questions (question_text) VALUES (?)",
                (text.strip(),),
            )
            connection.commit()
            return int(cursor.lastrowid)


def get_question_text_by_id(db_id: int) -> str:
    init_db()
    with _get_connection() as connection:
        if USE_POSTGRES and DATABASE_URL:
            cursor = connection.cursor(cursor_factory=RealDictCursor)
            cursor.execute(
                "SELECT question_text FROM questions WHERE id = %s",
                (int(db_id),),
            )
            row = cursor.fetchone()
        else:
            row = connection.execute(
                "SELECT question_text FROM questions WHERE id = ?",
                (int(db_id),),
            ).fetchone()
    return row["question_text"] if row else ""


def get_all_questions() -> List[Tuple[int, str]]:
    init_db()
    with _get_connection() as connection:
        if USE_POSTGRES and DATABASE_URL:
            cursor = connection.cursor(cursor_factory=RealDictCursor)
            cursor.execute(
                "SELECT id, question_text FROM questions ORDER BY id ASC"
            )
            rows = cursor.fetchall()
        else:
            rows = connection.execute(
                "SELECT id, question_text FROM questions ORDER BY id ASC"
            ).fetchall()
    return [(int(row["id"]), row["question_text"]) for row in rows]


def question_exists(text: str) -> bool:
    init_db()
    cleaned = _normalize_question(text)
    if not cleaned:
        return False

    with _get_connection() as connection:
        if USE_POSTGRES and DATABASE_URL:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT 1 FROM questions WHERE question_text = %s LIMIT 1",
                (cleaned,),
            )
            row = cursor.fetchone()
        else:
            row = connection.execute(
                "SELECT 1 FROM questions WHERE question_text = ? LIMIT 1",
                (cleaned,),
            ).fetchone()
    return row is not None


def _normalize_question(value: object) -> str:
    if value is None:
        return ""
    cleaned = str(value).strip()
    return cleaned


def _get_csv_files() -> List[Path]:
    files: List[Path] = []
    seen: set[Path] = set()
    for folder in DATA_FOLDERS:
        if not folder.exists():
            continue
        for file_path in sorted(folder.glob("*.csv")):
            if file_path not in seen:
                files.append(file_path)
                seen.add(file_path)
    return files


def _insert_unique_questions(connection: sqlite3.Connection, texts: Iterable[str]) -> int:
    inserted = 0
    existing_questions = {
        row[0] for row in connection.execute("SELECT question_text FROM questions").fetchall()
    }

    for text in texts:
        cleaned = _normalize_question(text)
        if not cleaned or cleaned in existing_questions:
            continue
        connection.execute(
            "INSERT INTO questions (question_text) VALUES (?)",
            (cleaned,),
        )
        existing_questions.add(cleaned)
        inserted += 1

    return inserted


def import_questions_from_csv(file_path: Path) -> None:
    with open(file_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        questions = [
            row[column]
            for row in reader
            for column in QUESTION_COLUMNS
            if column in row and row[column].strip()
        ]
    for question in questions:
        insert_question(question)


def import_questions_from_data_folder() -> int:
    init_db()
    total_inserted = 0

    with _get_connection() as connection:
        for csv_path in _get_csv_files():
            with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as file:
                reader = csv.DictReader(file)
                if not reader.fieldnames:
                    continue

                target_columns: List[str] = [
                    column for column in QUESTION_COLUMNS if column in reader.fieldnames
                ]

                if not target_columns:
                    target_columns = [
                        column for column in reader.fieldnames if "question" in column.lower()
                    ]

                if not target_columns:
                    continue

                values_to_insert: List[str] = []
                for row in reader:
                    for column_name in target_columns:
                        value = row.get(column_name)
                        if value is None:
                            continue
                        cleaned = _normalize_question(value)
                        if cleaned:
                            values_to_insert.append(cleaned)

                total_inserted += _insert_unique_questions(connection, values_to_insert)

        connection.commit()

    try:
        from faiss_indexer import sync_faiss_index_with_database

        sync_faiss_index_with_database()
    except Exception:
        pass

    return total_inserted


if __name__ == "__main__":
    count = import_questions_from_data_folder()
    print(f"Inserted {count} new questions into the database.")
