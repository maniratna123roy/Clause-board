"""Case creation and reads. The creator becomes the case's first partner."""

import uuid

from sqlalchemy import text

from app.core.errors import NotFound, Validation
from app.security.authorize import authorize, authorize_firm
from app.security.permissions import allowed_actions
from app.services import access
from app.services import audit as audit_service


def _uid() -> str:
    return uuid.uuid4().hex


def next_code(conn, firm_id: str) -> str:
    firm = conn.execute(
        text("SELECT code_prefix FROM firms WHERE id = :f"), {"f": firm_id}
    ).first()
    prefix = firm[0] if firm is not None else "CB"
    count = conn.execute(
        text("SELECT COUNT(*) FROM cases WHERE firm_id = :f"), {"f": firm_id}
    ).scalar()
    return f"{prefix}-{int(count) + 1:04d}"


def _resolve_client(
    conn, actor_id: str, firm_id: str, client_id: str | None, new_client_name: str | None
) -> str:
    if client_id:
        row = conn.execute(
            text("SELECT id FROM clients WHERE id = :c AND firm_id = :f"),
            {"c": client_id, "f": firm_id},
        ).first()
        if row is None:
            raise NotFound()
        return row[0]
    if new_client_name:
        authorize_firm(conn, actor_id, firm_id, "client.create")
        cid = _uid()
        conn.execute(
            text("INSERT INTO clients (id, firm_id, name) VALUES (:i, :f, :n)"),
            {"i": cid, "f": firm_id, "n": new_client_name},
        )
        return cid
    raise Validation("Choose a client or type a name for the new one.")


def create_case(
    conn,
    *,
    actor_id: str,
    firm_id: str,
    name: str,
    client_id: str | None = None,
    new_client_name: str | None = None,
    code: str | None = None,
    members: list[tuple[str, str]] = (),
    case_id: str | None = None,
) -> str:
    authorize_firm(conn, actor_id, firm_id, "case.create")
    client = _resolve_client(conn, actor_id, firm_id, client_id, new_client_name)
    cid = case_id or _uid()
    conn.execute(
        text(
            "INSERT INTO cases (id, firm_id, client_id, code, name, created_by) "
            "VALUES (:i, :f, :cl, :code, :n, :a)"
        ),
        {"i": cid, "f": firm_id, "cl": client, "code": code or next_code(conn, firm_id),
         "n": name, "a": actor_id},
    )
    conn.execute(
        text(
            "INSERT INTO case_memberships (id, case_id, user_id, role, granted_by) "
            "VALUES (:i, :c, :u, 'partner', :a)"
        ),
        {"i": _uid(), "c": cid, "u": actor_id, "a": actor_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=cid, action="case.create",
        object_type="case", object_id=cid,
    )
    for user_id, role in members:
        access.assign_member(conn, actor_id=actor_id, case_id=cid, user_id=user_id, role=role)
    return cid


def primary_firm(conn, user_id: str) -> str | None:
    row = conn.execute(
        text("SELECT firm_id FROM firm_memberships WHERE user_id = :u AND status = 'active' "
             "ORDER BY created_at LIMIT 1"),
        {"u": user_id},
    ).first()
    return None if row is None else row[0]


def list_cases(conn, user_id: str) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT c.id, c.code, c.name, cl.name AS client_name, f.name AS firm_name, "
            "cm.role AS my_role FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "JOIN clients cl ON cl.id = c.client_id "
            "JOIN firms f ON f.id = c.firm_id "
            "JOIN firm_memberships fm ON fm.user_id = cm.user_id AND fm.firm_id = c.firm_id "
            "WHERE cm.user_id = :u AND cm.status = 'active' AND fm.status = 'active' "
            "ORDER BY c.created_at"
        ),
        {"u": user_id},
    ).fetchall()
    return [
        {
            "id": r[0], "code": r[1], "name": r[2], "client_name": r[3],
            "firm_name": r[4], "my_role": r[5],
            "allowed_actions": allowed_actions(r[5]),
        }
        for r in rows
    ]


def get_case(conn, user_id: str, case_id: str) -> dict:
    role = authorize(conn, user_id, case_id, "case.view")
    row = conn.execute(
        text(
            "SELECT c.id, c.code, c.name, cl.name AS client_name, f.name AS firm_name "
            "FROM cases c JOIN clients cl ON cl.id = c.client_id JOIN firms f ON f.id = c.firm_id "
            "WHERE c.id = :c"
        ),
        {"c": case_id},
    ).first()
    if row is None:
        raise NotFound()
    return {
        "id": row[0], "code": row[1], "name": row[2], "client_name": row[3],
        "firm_name": row[4], "my_role": role, "allowed_actions": allowed_actions(role),
    }
