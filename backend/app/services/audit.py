"""Audit trail rows: ids, actions and hashes only, never document text."""

import json
import uuid

from sqlalchemy import text


def record(
    conn,
    *,
    actor_id: str | None,
    case_id: str | None,
    action: str,
    object_type: str | None = None,
    object_id: str | None = None,
    revision_id: str | None = None,
    meta: dict | None = None,
) -> None:
    conn.execute(
        text(
            "INSERT INTO audit_log (id, actor_id, case_id, action, object_type, object_id, "
            "revision_id, meta_json) VALUES (:i, :a, :c, :act, :ot, :oid, :r, :m)"
        ),
        {
            "i": uuid.uuid4().hex,
            "a": actor_id,
            "c": case_id,
            "act": action,
            "ot": object_type,
            "oid": object_id,
            "r": revision_id,
            "m": json.dumps(meta) if meta else None,
        },
    )


def case_activity(conn, case_id: str, limit: int = 100) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT a.ts, u.name AS actor, a.action, a.object_type, a.object_id, a.revision_id "
            "FROM audit_log a LEFT JOIN users u ON u.id = a.actor_id "
            "WHERE a.case_id = :c ORDER BY a.ts DESC, a.id DESC LIMIT :limit"
        ),
        {"c": case_id, "limit": limit},
    ).fetchall()
    return [
        {
            "ts": row[0], "actor": row[1] or "System", "action": row[2],
            "object_type": row[3], "object_id": row[4], "revision_id": row[5],
        }
        for row in rows
    ]


def recent_for_user(conn, user_id: str, limit: int = 20) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT a.ts, a.case_id, a.action FROM audit_log a "
            "JOIN case_memberships m ON m.case_id = a.case_id "
            "WHERE a.actor_id = :u AND m.status = 'active' "
            "ORDER BY a.ts DESC, a.id DESC LIMIT :limit"
        ),
        {"u": user_id, "limit": limit},
    ).fetchall()
    return [{"ts": row[0], "case_id": row[1], "action": row[2]} for row in rows]


def denied_for_user(conn, user_id: str, limit: int = 5) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT ts, case_id FROM audit_log "
            "WHERE actor_id = :u AND action = 'access.denied' "
            "ORDER BY ts DESC, id DESC LIMIT :limit"
        ),
        {"u": user_id, "limit": limit},
    ).fetchall()
    return [{"ts": row[0], "case_id": row[1]} for row in rows]
