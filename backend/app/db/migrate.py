"""Applies database/migrations/*.sql in order and records each version."""

import sqlite3
from datetime import UTC, datetime

from app.core.config import REPO_ROOT

MIGRATIONS_DIR = REPO_ROOT / "database" / "migrations"


def apply_migrations(database_path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    raw = sqlite3.connect(database_path, isolation_level=None)
    raw.execute("PRAGMA journal_mode=WAL")
    raw.execute("PRAGMA foreign_keys=ON")
    try:
        raw.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "version TEXT PRIMARY KEY, applied_at TEXT NOT NULL)"
        )
        applied = {row[0] for row in raw.execute("SELECT version FROM schema_migrations")}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            version = path.stem
            if version in applied:
                continue
            raw.executescript(path.read_text(encoding="utf-8"))
            raw.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")),
            )
    finally:
        raw.close()
