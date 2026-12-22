"""Role-specific dashboard aggregates computed from memberships only."""

from sqlalchemy import text

from app.services import audit as audit_service
from app.services.firm import firm_for_user


def _count(conn, sql: str, params: dict) -> int:
    value = conn.execute(text(sql), params).scalar()
    return int(value or 0)


def _visible_files_count(conn, user_id: str) -> int:
    return _count(
        conn,
        "SELECT COUNT(*) FROM source_files sf "
        "JOIN case_memberships m ON m.case_id = sf.case_id "
        "WHERE m.user_id = :u AND m.status = 'active' AND sf.status = 'active'",
        {"u": user_id},
    )


def _pending_invitations_count(conn, firm_id: str) -> int:
    from datetime import UTC, datetime

    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return _count(
        conn,
        "SELECT COUNT(*) FROM invitations WHERE firm_id = :f AND used_at IS NULL "
        "AND revoked_at IS NULL AND expires_at > :now",
        {"f": firm_id, "now": now},
    )


def _user_cases(conn, user_id: str) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT c.id, c.code, c.name FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "JOIN firm_memberships f ON f.user_id = cm.user_id AND f.firm_id = c.firm_id "
            "WHERE cm.user_id = :u AND cm.status = 'active' AND f.status = 'active' "
            "ORDER BY c.created_at"
        ),
        {"u": user_id},
    ).fetchall()
    return [{"id": row[0], "code": row[1], "name": row[2]} for row in rows]


def dashboard(conn, user_id: str, role: str) -> dict:
    cases = _user_cases(conn, user_id)
    metrics: dict[str, int] = {"cases": len(cases)}
    alerts: list[dict] = []
    sentences: list[str] = []
    firm = firm_for_user(conn, user_id)
    metrics["files"] = _visible_files_count(conn, user_id)
    if role == "partner" and firm:
        metrics["people"] = _count(
            conn,
            "SELECT COUNT(*) FROM firm_memberships "
            "WHERE firm_id = :f AND status = 'active'",
            {"f": firm["id"]},
        )
        metrics["pending_invitations"] = _pending_invitations_count(conn, firm["id"])
        alerts = audit_service.denied_for_user(conn, user_id)
        sentences.append(
            f"You are a partner at {firm['name']} with {metrics['cases']} case(s) you can open."
        )
    elif role == "editor":
        sentences.append(f"{metrics['cases']} case(s) are assigned to you across your firm.")
    elif cases:
        sentences.append(
            f"You are an invited reviewer on {cases[0]['name']}. "
            "You can read and comment, and ask for changes."
        )
    return {
        "role": role,
        "sentences": sentences,
        "metrics": metrics,
        "alerts": alerts,
        "cases": cases,
    }
