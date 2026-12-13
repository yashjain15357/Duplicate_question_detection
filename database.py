from contextlib import contextmanager
import csv
import io
import os
import sqlite3
from pathlib import Path
from typing import Iterable, Iterator, List, Tuple, Union

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

load_dotenv()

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

_db_initialized = False


class DuplicateQuestionError(ValueError):
    """Raised when inserting a question that already exists."""


def _get_database_url() -> str:
    url = (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def _is_postgres_enabled() -> bool:
    database_url = _get_database_url()
    use_postgres_raw = os.getenv("USE_POSTGRES")
    if use_postgres_raw is not None:
        return use_postgres_raw.strip().lower() in {"1", "true", "yes", "on"} and bool(database_url)
    return bool(database_url)


@contextmanager
def _get_connection() -> Iterator[Union[sqlite3.Connection, psycopg2.extensions.connection]]:
    if _is_postgres_enabled():
        conn = psycopg2.connect(_get_database_url(), connect_timeout=10)
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        if os.getenv("VERCEL"):
            raise RuntimeError(
                "DATABASE_URL is not configured. Vercel serverless functions require Neon/PostgreSQL."
            )
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


def init_db(force: bool = False) -> None:
    global _db_initialized
    if _db_initialized and not force:
        return

    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS questions (
                        id SERIAL PRIMARY KEY,
                        question_text TEXT NOT NULL
                    )
                    """
                )
                cursor.execute(
                    """
                    CREATE UNIQUE INDEX IF NOT EXISTS uq_questions_text_md5
                    ON questions ((md5(question_text)::uuid))
                    """
                )
        else:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_text TEXT NOT NULL UNIQUE
                )
                """
            )
    _db_initialized = True


def insert_question(text: str) -> int:
    init_db()
    cleaned = text.strip()
    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO questions (question_text)
                    VALUES (%s)
                    ON CONFLICT ((md5(question_text)::uuid)) DO NOTHING
                    RETURNING id
                    """,
                    (cleaned,),
                )
                row = cursor.fetchone()
                if row is None:
                    raise DuplicateQuestionError("Question already exists in the database.")
                return int(row[0])
        else:
            try:
                cursor = connection.execute(
                    "INSERT INTO questions (question_text) VALUES (?)",
                    (cleaned,),
                )
                return int(cursor.lastrowid)
            except sqlite3.IntegrityError as exc:
                raise DuplicateQuestionError("Question already exists in the database.") from exc


def get_question_text_by_id(db_id: int) -> str:
    init_db()
    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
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


def get_recent_questions(limit: int = 10) -> List[Tuple[int, str]]:
    init_db()
    safe_limit = max(1, min(int(limit), 100))
    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    "SELECT id, question_text FROM questions ORDER BY id DESC LIMIT %s",
                    (safe_limit,),
                )
                rows = cursor.fetchall()
        else:
            rows = connection.execute(
                "SELECT id, question_text FROM questions ORDER BY id DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
    return [(int(row["id"]), row["question_text"]) for row in rows]


def get_all_questions(limit: int | None = None) -> List[Tuple[int, str]]:
    init_db()
    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                if limit is not None:
                    cursor.execute(
                        "SELECT id, question_text FROM questions ORDER BY id ASC LIMIT %s",
                        (int(limit),),
                    )
                else:
                    cursor.execute(
                        "SELECT id, question_text FROM questions ORDER BY id ASC"
                    )
                rows = cursor.fetchall()
        else:
            if limit is not None:
                rows = connection.execute(
                    "SELECT id, question_text FROM questions ORDER BY id ASC LIMIT ?",
                    (int(limit),),
                ).fetchall()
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
        if _is_postgres_enabled():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 1 FROM questions
                    WHERE md5(question_text)::uuid = md5(%s)::uuid
                      AND question_text = %s
                    LIMIT 1
                    """,
                    (cleaned, cleaned),
                )
                row = cursor.fetchone()
        else:
            row = connection.execute(
                "SELECT 1 FROM questions WHERE question_text = ? LIMIT 1",
                (cleaned,),
            ).fetchone()
    return row is not None


def check_db_connection() -> bool:
    with _get_connection() as connection:
        if _is_postgres_enabled():
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        else:
            connection.execute("SELECT 1").fetchone()
    return True


def _normalize_question(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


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
        try:
            insert_question(question)
        except DuplicateQuestionError:
            continue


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

                if _is_postgres_enabled():
                    for value in values_to_insert:
                        try:
                            insert_question(value)
                            total_inserted += 1
                        except DuplicateQuestionError:
                            continue
                else:
                    total_inserted += _insert_unique_questions(connection, values_to_insert)

    try:
        from faiss_indexer import sync_faiss_index_with_database

        sync_faiss_index_with_database()
    except Exception:
        pass

    return total_inserted


def migrate_sqlite_to_postgres(batch_size: int = 100000) -> int:
    """Stream unique question rows from local SQLite to Neon/PostgreSQL using COPY."""
    if not _is_postgres_enabled():
        raise RuntimeError("Set USE_POSTGRES=true and DATABASE_URL before migration.")
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Local SQLite database not found: {DB_PATH}")

    init_db()

    total_inserted = 0
    batch_num = 0

    with sqlite3.connect(DB_PATH) as sqlite_connection:
        sqlite_cursor = sqlite_connection.cursor()
        sqlite_cursor.execute("SELECT question_text FROM questions ORDER BY id ASC")

        while True:
            rows = sqlite_cursor.fetchmany(batch_size)
            if not rows:
                break

            batch_num += 1
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            row_count = 0
            for (raw_text,) in rows:
                cleaned = _normalize_question(raw_text)
                if cleaned:
                    writer.writerow([cleaned])
                    row_count += 1

            if row_count == 0:
                continue

            buffer.seek(0)
            with _get_connection() as postgres_connection:
                with postgres_connection.cursor() as pg_cursor:
                    pg_cursor.execute(
                        "CREATE TEMP TABLE _staging_questions (question_text TEXT) ON COMMIT DROP"
                    )
                    pg_cursor.copy_expert(
                        "COPY _staging_questions (question_text) FROM STDIN WITH (FORMAT csv)",
                        buffer,
                    )
                    pg_cursor.execute(
                        """
                        INSERT INTO questions (question_text)
                        SELECT question_text FROM _staging_questions
                        ON CONFLICT ((md5(question_text)::uuid)) DO NOTHING
                        """
                    )
                    inserted = max(pg_cursor.rowcount, 0)
                    total_inserted += inserted

            print(
                f"Batch {batch_num}: processed {row_count} rows, inserted {inserted} new "
                f"(total inserted: {total_inserted})",
                flush=True,
            )

    return total_inserted


if __name__ == "__main__":
    if _is_postgres_enabled():
        count = migrate_sqlite_to_postgres()
        print(f"Migrated {count} new questions from SQLite to Neon/PostgreSQL.")
    else:
        count = import_questions_from_data_folder()
        print(f"Inserted {count} new questions into SQLite.")
