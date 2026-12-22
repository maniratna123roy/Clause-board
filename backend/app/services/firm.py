"""Firm-level rules: registration, staff membership, clients, invitations, directory."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.core.errors import NotFound, Validation
from app.security import crypto
from app.security.authorize import authorize_firm
from app.security.passwords import hash_password
from app.services import audit as audit_service

INVITE_TTL_HOURS = 48


def _uid() -> str:
    return uuid.uuid4().hex


def _now(offset_hours: int = 0) -> str:
    stamp = datetime.now(UTC) + timedelta(hours=offset_hours)
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def _token_pair() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user(conn, *, user_id: str | None, name: str, email: str, password: str) -> str:
    existing = conn.execute(
        text("SELECT id FROM users WHERE email = :email COLLATE NOCASE"), {"email": email}
    ).first()
    if existing is not None:
        raise Validation("An account with this email already exists.")
    uid = user_id or _uid()
    conn.execute(
        text("INSERT INTO users (id, email, name, password_hash) VALUES (:i, :e, :n, :p)"),
        {"i": uid, "e": email, "n": name, "p": hash_password(password)},
    )
    return uid


def add_firm_member(
    conn, *, firm_id: str, user_id: str, role: str, invited_by: str | None = None
) -> None:
    conn.execute(
        text(
            "INSERT INTO firm_memberships (id, user_id, firm_id, role, invited_by) "
            "VALUES (:i, :u, :f, :r, :b)"
        ),
        {"i": _uid(), "u": user_id, "f": firm_id, "r": role, "b": invited_by},
    )


def register_firm(
    conn,
    *,
    firm_name: str,
    code_prefix: str,
    partner_name: str,
    partner_email: str,
    partner_password: str,
    firm_id: str | None = None,
    partner_user_id: str | None = None,
) -> tuple[str, str]:
    """Creates the firm and its first partner. Returns (firm_id, partner_user_id)."""
    fid = firm_id or _uid()
    conn.execute(
        text("INSERT INTO firms (id, name, code_prefix) VALUES (:i, :n, :p)"),
        {"i": fid, "n": firm_name, "p": code_prefix},
    )
    uid = create_user(
        conn, user_id=partner_user_id, name=partner_name,
        email=partner_email, password=partner_password,
    )
    add_firm_member(conn, firm_id=fid, user_id=uid, role="partner")
    audit_service.record(
        conn, actor_id=uid, case_id=None, action="firm.register",
        object_type="firm", object_id=fid,
    )
    return fid, uid


def seed_staff_member(
    conn,
    *,
    firm_id: str,
    user_id: str,
    name: str,
    email: str,
    password: str,
    role: str,
    invited_by: str | None,
) -> str:
    """Seed path: staff created with explicit ids through the same primitives."""
    uid = create_user(conn, user_id=user_id, name=name, email=email, password=password)
    add_firm_member(conn, firm_id=firm_id, user_id=uid, role=role, invited_by=invited_by)
    return uid


def create_client(conn, *, actor_id: str, firm_id: str, name: str,
                  client_id: str | None = None) -> str:
    authorize_firm(conn, actor_id, firm_id, "client.create")
    duplicate = conn.execute(
        text("SELECT id FROM clients WHERE firm_id = :f AND name = :n"), {"f": firm_id, "n": name}
    ).first()
    if duplicate is not None:
        raise Validation("A client with that name already exists.")
    cid = client_id or _uid()
    conn.execute(
        text("INSERT INTO clients (id, firm_id, name) VALUES (:i, :f, :n)"),
        {"i": cid, "f": firm_id, "n": name},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=None, action="client.create",
        object_type="client", object_id=cid,
    )
    return cid


def list_clients(conn, user_id: str, firm_id: str) -> list[dict]:
    authorize_firm(conn, user_id, firm_id, "firm.view_directory")
    rows = conn.execute(
        text("SELECT id, name FROM clients WHERE firm_id = :f ORDER BY name"),
        {"f": firm_id},
    ).fetchall()
    return [{"id": row[0], "name": row[1]} for row in rows]


def directory(conn, user_id: str, firm_id: str) -> dict:
    authorize_firm(conn, user_id, firm_id, "firm.view_directory")
    members = conn.execute(
        text(
            "SELECT u.id, u.name, u.email, fm.role, fm.status, "
            "(SELECT COUNT(*) FROM case_memberships cm JOIN cases c ON c.id = cm.case_id "
            " WHERE cm.user_id = u.id AND c.firm_id = :f AND cm.status = 'active') AS cases "
            "FROM firm_memberships fm JOIN users u ON u.id = fm.user_id "
            "WHERE fm.firm_id = :f AND fm.status = 'active' ORDER BY u.name"
        ),
        {"f": firm_id},
    ).fetchall()
    pending = list_invitations(conn, user_id, firm_id)
    return {
        "members": [
            {
                "id": row[0], "name": row[1], "email": row[2], "role": row[3],
                "status": row[4], "cases": int(row[5]),
            }
            for row in members
        ],
        "pending": pending,
    }


def invite_to_firm(conn, *, actor_id: str, firm_id: str, email: str, role: str) -> tuple[str, str]:
    authorize_firm(conn, actor_id, firm_id, "firm.invite")
    if role not in ("partner", "editor"):
        raise Validation("Invite a colleague as a partner or an editor.")
    token, token_hash = _token_pair()
    invitation_id = _uid()
    token_enc = crypto.encrypt_secret(token, invitation_id)
    conn.execute(
        text(
            "INSERT INTO invitations (id, kind, firm_id, email, firm_role, token_hash, "
            "token_enc, expires_at, created_by) "
            "VALUES (:i, 'firm', :f, :e, :r, :t, :te, :x, :a)"
        ),
        {
            "i": invitation_id, "f": firm_id, "e": email, "r": role, "t": token_hash,
            "te": token_enc, "x": _now(INVITE_TTL_HOURS), "a": actor_id,
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=None, action="invite.create",
        object_type="invitation", meta={"kind": "firm", "role": role},
    )
    return token, invitation_id


def list_invitations(conn, user_id: str, firm_id: str) -> list[dict]:
    authorize_firm(conn, user_id, firm_id, "firm.view_directory")
    rows = conn.execute(
        text(
            "SELECT id, email, firm_role, case_role, expires_at, used_at, revoked_at, token_enc "
            "FROM invitations WHERE firm_id = :f ORDER BY created_at DESC"
        ),
        {"f": firm_id},
    ).fetchall()
    return [_invitation_view(row) for row in rows]


def _invitation_view(row) -> dict:
    invitation_id, email, firm_role, case_role, expires_at, used_at, revoked_at, token_enc = row
    if revoked_at is not None or used_at is not None:
        state = "Used" if used_at else "Revoked"
    elif expires_at <= _now():
        state = "Expired"
    else:
        state = "Pending"
    token = None
    if state == "Pending" and token_enc:
        token = crypto.decrypt_secret(token_enc, invitation_id)
    return {
        "id": invitation_id, "email": email, "role": case_role or firm_role,
        "expires_at": expires_at, "state": state, "token": token,
    }


def change_firm_role(conn, *, actor_id: str, firm_id: str, user_id: str, role: str) -> None:
    authorize_firm(conn, actor_id, firm_id, "firm.manage_members")
    if role not in ("partner", "editor", "guest"):
        raise Validation("Choose a valid firm role.")
    membership = conn.execute(
        text(
            "SELECT id, role FROM firm_memberships WHERE user_id = :u AND firm_id = :f "
            "AND status = 'active'"
        ),
        {"u": user_id, "f": firm_id},
    ).first()
    if membership is None:
        raise NotFound()
    if membership[1] == "partner" and role != "partner":
        partners = conn.execute(
            text("SELECT COUNT(*) FROM firm_memberships WHERE firm_id = :f "
                 "AND role = 'partner' AND status = 'active'"),
            {"f": firm_id},
        ).scalar()
        if int(partners) <= 1:
            raise Validation("Every firm keeps at least one partner.")
        _check_case_ceiling_violations(conn, firm_id, user_id, role)
    conn.execute(
        text("UPDATE firm_memberships SET role = :r WHERE id = :m"),
        {"r": role, "m": membership[0]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=None, action="firm.role.change",
        object_type="user", object_id=user_id, meta={"role": role},
    )


def _check_case_ceiling_violations(conn, firm_id: str, user_id: str, new_firm_role: str) -> None:
    """Raise Validation if the new firm role would violate case role ceilings."""
    from app.services.access import ROLE_CEILING
    
    allowed_case_roles = ROLE_CEILING.get(new_firm_role, set())
    violations = conn.execute(
        text(
            "SELECT cm.role FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "WHERE c.firm_id = :f AND cm.user_id = :u AND cm.status = 'active'"
        ),
        {"f": firm_id, "u": user_id},
    ).fetchall()
    for (case_role,) in violations:
        if case_role not in allowed_case_roles:
            raise Validation(
                f"This person is a case {case_role} on some cases. "
                f"Change their case roles first, then update their firm role."
            )



def deactivate_member(conn, *, actor_id: str, firm_id: str, user_id: str) -> None:
    authorize_firm(conn, actor_id, firm_id, "firm.manage_members")
    membership = conn.execute(
        text(
            "SELECT id, role FROM firm_memberships WHERE user_id = :u AND firm_id = :f "
            "AND status = 'active'"
        ),
        {"u": user_id, "f": firm_id},
    ).first()
    if membership is None:
        raise NotFound()
    if membership[1] == "partner":
        partners = conn.execute(
            text("SELECT COUNT(*) FROM firm_memberships WHERE firm_id = :f "
                 "AND role = 'partner' AND status = 'active'"),
            {"f": firm_id},
        ).scalar()
        if int(partners) <= 1:
            raise Validation("Every firm keeps at least one partner.")
    conn.execute(
        text("UPDATE firm_memberships SET status = 'deactivated' WHERE id = :m"),
        {"m": membership[0]},
    )
    revoked = conn.execute(
        text(
            "UPDATE case_memberships SET status = 'revoked', revoked_at = :now, revoked_by = :a "
            "WHERE user_id = :u AND status = 'active' "
            "AND case_id IN (SELECT id FROM cases WHERE firm_id = :f)"
        ),
        {"now": _now(), "a": actor_id, "u": user_id, "f": firm_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=None, action="firm.member.deactivate",
        object_type="user", object_id=user_id,
        meta={"case_memberships_revoked": revoked.rowcount},
    )


def firm_for_user(conn, user_id: str) -> dict | None:
    row = conn.execute(
        text(
            "SELECT f.id, f.name, fm.role FROM firm_memberships fm "
            "JOIN firms f ON f.id = fm.firm_id "
            "WHERE fm.user_id = :u AND fm.status = 'active' LIMIT 1"
        ),
        {"u": user_id},
    ).first()
    if row is None:
        return None
    return {"id": row[0], "name": row[1], "role": row[2]}
