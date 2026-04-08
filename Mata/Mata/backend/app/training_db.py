from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parents[2] / "training_data.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS training_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                session_id TEXT NOT NULL,
                task_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                email_id TEXT,
                action_json TEXT NOT NULL,
                reward REAL NOT NULL,
                done INTEGER NOT NULL,
                feedback TEXT,
                info_json TEXT
            )
            """
        )
        conn.commit()


def log_event(
    session_id: str,
    task_id: str,
    step: int,
    email_id: str | None,
    action: dict[str, Any],
    reward: float,
    done: bool,
    feedback: str,
    info: dict[str, Any],
) -> None:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO training_events
            (created_at, session_id, task_id, step, email_id, action_json, reward, done, feedback, info_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                session_id,
                task_id,
                step,
                email_id,
                json.dumps(action, ensure_ascii=True),
                float(reward),
                1 if done else 0,
                feedback,
                json.dumps(info, ensure_ascii=True),
            ),
        )
        conn.commit()


def fetch_summary() -> dict[str, Any]:
    with _connect() as conn:
        total_steps = conn.execute("SELECT COUNT(*) AS c FROM training_events").fetchone()["c"]
        sessions = conn.execute("SELECT COUNT(DISTINCT session_id) AS c FROM training_events").fetchone()["c"]
        avg_reward = conn.execute("SELECT COALESCE(AVG(reward), 0.0) AS a FROM training_events").fetchone()["a"]
        rows = conn.execute(
            """
            SELECT task_id, COUNT(*) AS steps, COALESCE(AVG(reward), 0.0) AS avg_reward
            FROM training_events
            GROUP BY task_id
            ORDER BY task_id
            """
        ).fetchall()

    by_task = [
        {
            "task_id": row["task_id"],
            "steps": int(row["steps"]),
            "avg_reward": round(float(row["avg_reward"]), 4),
        }
        for row in rows
    ]

    return {
        "db_path": str(DB_PATH),
        "sessions": int(sessions),
        "total_steps": int(total_steps),
        "avg_reward": round(float(avg_reward), 4),
        "by_task": by_task,
    }


def fetch_events(limit: int = 200) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT created_at, session_id, task_id, step, email_id, action_json, reward, done, feedback, info_json
            FROM training_events
            ORDER BY id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()

    events: list[dict[str, Any]] = []
    for row in rows:
        events.append(
            {
                "created_at": row["created_at"],
                "session_id": row["session_id"],
                "task_id": row["task_id"],
                "step": int(row["step"]),
                "email_id": row["email_id"],
                "action": json.loads(row["action_json"]),
                "reward": round(float(row["reward"]), 4),
                "done": bool(row["done"]),
                "feedback": row["feedback"],
                "info": json.loads(row["info_json"]) if row["info_json"] else {},
            }
        )
    return events
