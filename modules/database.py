import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _connect(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with _connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ranking_sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                job_description TEXT NOT NULL,
                uploaded_count INTEGER NOT NULL,
                results_json TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tailor_sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                mode TEXT NOT NULL,
                job_description TEXT NOT NULL,
                resume_text TEXT NOT NULL,
                result_json TEXT NOT NULL
            )
            """
        )
        connection.commit()


def save_ranking_session(db_path: Path, job_description: str, uploaded_count: int, results: list[dict]) -> str:
    session_id = uuid.uuid4().hex
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as connection:
        connection.execute(
            """
            INSERT INTO ranking_sessions (id, created_at, job_description, uploaded_count, results_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (session_id, created_at, job_description, uploaded_count, json.dumps(results)),
        )
        connection.commit()
    return session_id


def save_tailor_session(db_path: Path, mode: str, job_description: str, resume_text: str, result: dict) -> str:
    session_id = uuid.uuid4().hex
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as connection:
        connection.execute(
            """
            INSERT INTO tailor_sessions (id, created_at, mode, job_description, resume_text, result_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, created_at, mode, job_description, resume_text, json.dumps(result)),
        )
        connection.commit()
    return session_id


def get_counts(db_path: Path) -> dict[str, int]:
    with _connect(db_path) as connection:
        ranking_count = connection.execute("SELECT COUNT(*) FROM ranking_sessions").fetchone()[0]
        tailor_count = connection.execute("SELECT COUNT(*) FROM tailor_sessions").fetchone()[0]
    return {
        "ranking_sessions": int(ranking_count),
        "tailor_sessions": int(tailor_count),
    }
