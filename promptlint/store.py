'''SQLite persistence for lint runs.'''

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Iterable

from .linter import Report

SCHEMA = '''
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    max_tokens INTEGER NOT NULL,
    max_line INTEGER NOT NULL,
    file_count INTEGER NOT NULL,
    issue_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    line INTEGER NOT NULL,
    code TEXT NOT NULL,
    message TEXT NOT NULL
);
'''


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    if str(path.parent) not in ('', '.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.executescript(SCHEMA)
    return connection


def record_run(db_path: str | Path, reports: Iterable[Report], max_tokens: int, max_line: int) -> int:
    collected = list(reports)
    connection = connect(db_path)
    try:
        started_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
        issue_count = sum(len(report.issues) for report in collected)
        cursor = connection.execute(
            'INSERT INTO runs (started_at, max_tokens, max_line, file_count, issue_count) VALUES (?, ?, ?, ?, ?)',
            (started_at, max_tokens, max_line, len(collected), issue_count),
        )
        run_id = int(cursor.lastrowid)
        rows = [
            (run_id, issue.path, issue.line, issue.code, issue.message)
            for report in collected
            for issue in report.issues
        ]
        connection.executemany(
            'INSERT INTO issues (run_id, path, line, code, message) VALUES (?, ?, ?, ?, ?)',
            rows,
        )
        connection.commit()
        return run_id
    finally:
        connection.close()


def recent_runs(db_path: str | Path, limit: int = 5) -> list[tuple]:
    connection = connect(db_path)
    try:
        return connection.execute(
            'SELECT id, started_at, file_count, issue_count FROM runs ORDER BY id DESC LIMIT ?',
            (limit,),
        ).fetchall()
    finally:
        connection.close()
