"""Engine, PRAGMAs and the single write path (BEGIN IMMEDIATE)."""

import os
from contextlib import contextmanager

from sqlalchemy import create_engine, event

from app.core.config import get_settings

_ARMED_FAULTS: set[str] = set()


def arm_fault(name: str) -> None:
    _ARMED_FAULTS.add(name)


def fault_point(name: str) -> None:
    """Dev-only crash hook, active only when DEV_TOOLS=1 and armed."""
    if not get_settings().dev_tools:
        return
    if name in _ARMED_FAULTS or os.environ.get("FAULT_INJECT") == name:
        os._exit(1)

_PRAGMAS = (
    "PRAGMA journal_mode=WAL",
    "PRAGMA synchronous=FULL",
    "PRAGMA foreign_keys=ON",
    "PRAGMA busy_timeout=5000",
)


def build_engine(database_path):
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _set_pragmas(dbapi_connection, _record):  # noqa: ANN001
        dbapi_connection.isolation_level = None
        for pragma in _PRAGMAS:
            dbapi_connection.execute(pragma)

    return engine


_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = build_engine(get_settings().database_path)
    return _engine


def reset_engine() -> None:
    global _engine
    _engine = None


def read():
    return engine().connect()


@contextmanager
def write_tx():
    """The only way to write: one BEGIN IMMEDIATE transaction per change."""
    with engine().connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.exec_driver_sql("ROLLBACK")
            raise
        else:
            conn.exec_driver_sql("COMMIT")
