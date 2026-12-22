"""Case-level access: assignment, role changes, removal, invitations, acceptance."""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.core.errors import NotFound, Validation
from app.security import crypto
from app.security.authorize import authorize
from app.security.passwords import hash_password
from app.services import audit as audit_service

ROLE_CEILING = {
    "partner": {"partner", "editor", "reviewer"},
    "editor": {"editor", "reviewer"},
    "guest": {"reviewer"},
}
INVITE_TTL_HOURS = 48


def _uid() -> str:
    return uuid.uuid4().hex


def _now(offset_hours: int = 0) -> str:
    stamp = datetime.now(UTC) + timedelta(hours=offset_hours)
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def firm_role(conn, user_id: str, firm_id: str) -> str | None:
    row = conn.execute(
        text("SELECT role FROM firm_memberships "
             "WHERE user_id = :u AND firm_id = :f AND status = 'active'"),
        {"u": user_id, "f": firm_id},
    ).first()
    return None if row is None else row[0]


def case_firm(conn, case_id: str) -> str | None:
    row = conn.execute(
        text("SELECT firm_id FROM cases WHERE id = :c"), {"c": case_id}
    ).first()
    return None if row is None else row[0]


def assign_member(conn, *, actor_id: str, case_id: str, user_id: str, role: str) -> None:
    authorize(conn, actor_id, case_id, "case.manage_members")
    firm_id = case_firm(conn, case_id)
    if firm_id is None:
        raise NotFound()
    firm = firm_role(conn, user_id, firm_id)
    if firm is None:
        raise Validation("That person is not an active member of this firm.")
    _check_ceiling(firm, role)
    existing = conn.execute(
        text("SELECT id, status FROM case_memberships WHERE case_id = :c AND user_id = :u"),
        {"c": case_id, "u": user_id},
    ).first()
    if existing is None:
        conn.execute(
            text(
                "INSERT INTO case_memberships (id, case_id, user_id, role, granted_by) "
                "VALUES (:i, :c, :u, :r, :a)"
            ),
            {"i": _uid(), "c": case_id, "u": user_id, "r": role, "a": actor_id},
        )
    else:
        conn.execute(
            text(
                "UPDATE case_memberships SET role = :r, status = 'active', granted_by = :a, "
                "revoked_at = NULL, revoked_by = NULL WHERE id = :m"
            ),
            {"r": role, "a": actor_id, "m": existing[0]},
        )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="member.assign",
        object_type="user", object_id=user_id, meta={"role": role},
    )


def change_role(conn, *, actor_id: str, case_id: str, user_id: str, role: str) -> None:
    authorize(conn, actor_id, case_id, "case.manage_members")
    membership = _active_membership(conn, case_id, user_id)
    firm_id = case_firm(conn, case_id)
    firm = firm_role(conn, user_id, firm_id or "")
    if firm is None:
        raise NotFound()
    _check_ceiling(firm, role)
    if membership[1] == "partner" and role != "partner":
        _require_other_partner(conn, case_id, user_id)
    conn.execute(
        text("UPDATE case_memberships SET role = :r WHERE id = :m"),
        {"r": role, "m": membership[0]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="case.role.change",
        object_type="user", object_id=user_id, meta={"role": role},
    )


def remove_member(conn, *, actor_id: str, case_id: str, user_id: str) -> None:
    authorize(conn, actor_id, case_id, "case.manage_members")
    membership = _active_membership(conn, case_id, user_id)
    if membership[1] == "partner":
        _require_other_partner(conn, case_id, user_id)
    conn.execute(
        text(
            "UPDATE case_memberships SET status = 'revoked', revoked_at = :now, "
            "revoked_by = :a WHERE id = :m"
        ),
        {"now": _now(), "a": actor_id, "m": membership[0]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="member.remove",
        object_type="user", object_id=user_id,
    )


def _active_membership(conn, case_id: str, user_id: str):
    row = conn.execute(
        text(
            "SELECT id, role FROM case_memberships WHERE case_id = :c AND user_id = :u "
            "AND status = 'active'"
        ),
        {"c": case_id, "u": user_id},
    ).first()
    if row is None:
        raise NotFound()
    return row


def _require_other_partner(conn, case_id: str, user_id: str) -> None:
    partners = conn.execute(
        text(
            "SELECT COUNT(*) FROM case_memberships WHERE case_id = :c AND role = 'partner' "
            "AND status = 'active' AND user_id != :u"
        ),
        {"c": case_id, "u": user_id},
    ).scalar()
    if int(partners) < 1:
        raise Validation(
            "Every case needs at least one partner. Add another partner before removing this one."
        )


def _check_ceiling(firm_role_name: str, role: str) -> None:
    if role not in ROLE_CEILING[firm_role_name]:
        raise Validation("Editors can't be partners on a case. Change their firm role first.")


def list_members(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT u.id, u.name, u.email, cm.role, cm.status, fm.role AS firm_role "
            "FROM case_memberships cm JOIN users u ON u.id = cm.user_id "
            "LEFT JOIN firm_memberships fm ON fm.user_id = u.id AND fm.firm_id = "
            "(SELECT firm_id FROM cases WHERE id = :c) "
            "WHERE cm.case_id = :c ORDER BY cm.created_at"
        ),
        {"c": case_id},
    ).fetchall()
    return [
        {
            "id": row[0], "name": row[1], "email": row[2], "role": row[3],
            "status": row[4], "firm_role": row[5],
        }
        for row in rows
    ]


def assignable_people(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.manage_members")
    firm_id = case_firm(conn, case_id)
    rows = conn.execute(
        text(
            "SELECT u.id, u.name, u.email, fm.role FROM firm_memberships fm "
            "JOIN users u ON u.id = fm.user_id "
            "WHERE fm.firm_id = :f AND fm.status = 'active' AND u.id NOT IN "
            "(SELECT user_id FROM case_memberships WHERE case_id = :c AND status = 'active') "
            "ORDER BY u.name"
        ),
        {"f": firm_id, "c": case_id},
    ).fetchall()
    return [
        {
            "id": row[0], "name": row[1], "email": row[2], "firm_role": row[3],
            "allowed_roles": sorted(ROLE_CEILING[row[3]]),
        }
        for row in rows
    ]


def create_case_invitation(
    conn, *, actor_id: str, case_id: str, email: str, case_role: str = "reviewer"
) -> tuple[str, str]:
    authorize(conn, actor_id, case_id, "case.manage_members")
    if case_role != "reviewer":
        raise Validation("Outside invitations make someone an invited reviewer on this case.")
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    firm_id = case_firm(conn, case_id)
    invitation_id = _uid()
    token_enc = crypto.encrypt_secret(token, invitation_id)
    conn.execute(
        text(
            "INSERT INTO invitations (id, kind, firm_id, case_id, email, case_role, token_hash, "
            "token_enc, expires_at, created_by) "
            "VALUES (:i, 'case', :f, :c, :e, 'reviewer', :t, :te, :x, :a)"
        ),
        {
            "i": invitation_id, "f": firm_id, "c": case_id, "e": email, "t": token_hash,
            "te": token_enc, "x": _now(INVITE_TTL_HOURS), "a": actor_id,
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="invite.create",
        object_type="invitation", meta={"kind": "case"},
    )
    return token, invitation_id


def list_case_invitations(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.manage_members")
    rows = conn.execute(
        text(
            "SELECT id, email, case_role, expires_at, used_at, revoked_at, token_enc "
            "FROM invitations WHERE case_id = :c ORDER BY created_at DESC"
        ),
        {"c": case_id},
    ).fetchall()
    views = []
    for row in rows:
        invitation_id, email, role, expires_at, used_at, revoked_at, token_enc = row
        state = "Used" if used_at else ("Revoked" if revoked_at else
                                        ("Expired" if expires_at <= _now() else "Pending"))
        token = None
        if state == "Pending" and token_enc:
            token = crypto.decrypt_secret(token_enc, invitation_id)
        views.append(
            {"id": invitation_id, "email": email, "role": role,
             "expires_at": expires_at, "state": state, "token": token}
        )
    return views


def revoke_invitation(conn, *, actor_id: str, case_id: str, invitation_id: str) -> None:
    authorize(conn, actor_id, case_id, "case.manage_members")
    result = conn.execute(
        text(
            "UPDATE invitations SET revoked_at = :now WHERE id = :i AND case_id = :c "
            "AND used_at IS NULL AND revoked_at IS NULL"
        ),
        {"now": _now(), "i": invitation_id, "c": case_id},
    )
    if result.rowcount != 1:
        raise NotFound()
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="invite.revoke",
        object_type="invitation", object_id=invitation_id,
    )


def invitation_details(conn, token: str) -> dict:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    row = conn.execute(
        text(
            "SELECT i.kind, i.email, i.firm_role, i.case_role, i.expires_at, i.used_at, "
            "i.revoked_at, f.name, c.name FROM invitations i "
            "LEFT JOIN firms f ON f.id = i.firm_id "
            "LEFT JOIN cases c ON c.id = i.case_id WHERE i.token_hash = :t"
        ),
        {"t": token_hash},
    ).first()
    if row is None:
        raise NotFound()
    kind, email, firm_role, case_role, expires_at, used_at, revoked_at, firm_name, case_name = row
    if used_at or revoked_at or expires_at <= _now():
        raise NotFound()
    existing = conn.execute(
        text("SELECT id FROM users WHERE email = :e COLLATE NOCASE"), {"e": email}
    ).first()
    return {
        "kind": kind, "email": email,
        "role": "reviewer" if case_role == "reviewer" else (case_role or firm_role),
        "firm_name": firm_name, "case_name": case_name,
        "needs_account": existing is None,
    }


def accept_invitation(conn, *, token: str, name: str | None, password: str | None) -> dict:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    invitation = conn.execute(
        text("SELECT * FROM invitations WHERE token_hash = :t"), {"t": token_hash}
    ).first()
    if invitation is None:
        raise NotFound()
    row = dict(invitation._mapping)
    claimed = conn.execute(
        text(
            "UPDATE invitations SET used_at = :now WHERE token_hash = :t "
            "AND used_at IS NULL AND expires_at > :now2 AND revoked_at IS NULL"
        ),
        {"now": _now(), "t": token_hash, "now2": _now()},
    )
    if claimed.rowcount != 1:
        raise NotFound()
    user = conn.execute(
        text("SELECT id FROM users WHERE email = :e COLLATE NOCASE"), {"e": row["email"]}
    ).first()
    if user is None:
        if not name or not password:
            raise Validation("Set your name and a password to finish the invitation.")
        user_id = _uid()
        conn.execute(
            text("INSERT INTO users (id, email, name, password_hash) VALUES (:i, :e, :n, :p)"),
            {"i": user_id, "e": row["email"], "n": name, "p": hash_password(password)},
        )
    else:
        user_id = user[0]
    audit_actor = user_id
    if row["kind"] == "firm":
        conn.execute(
            text(
                "INSERT INTO firm_memberships (id, user_id, firm_id, role, invited_by) "
                "VALUES (:i, :u, :f, :r, :b)"
            ),
            {
                "i": _uid(), "u": user_id, "f": row["firm_id"],
                "r": row["firm_role"], "b": row["created_by"],
            },
        )
    else:
        membership = conn.execute(
            text(
                "SELECT id FROM firm_memberships WHERE user_id = :u AND firm_id = :f"
            ),
            {"u": user_id, "f": row["firm_id"]},
        ).first()
        if membership is None:
            conn.execute(
                text(
                    "INSERT INTO firm_memberships (id, user_id, firm_id, role, invited_by) "
                    "VALUES (:i, :u, :f, 'guest', :b)"
                ),
                {"i": _uid(), "u": user_id, "f": row["firm_id"], "b": row["created_by"]},
            )
        else:
            conn.execute(
                text("UPDATE firm_memberships SET status = 'active' WHERE id = :m"),
                {"m": membership[0]},
            )
        conn.execute(
            text(
                "INSERT INTO case_memberships (id, case_id, user_id, role, granted_by) "
                "VALUES (:i, :c, :u, 'reviewer', :a)"
            ),
            {"i": _uid(), "c": row["case_id"], "u": user_id, "a": row["created_by"]},
        )
    audit_service.record(
        conn, actor_id=audit_actor, case_id=row["case_id"], action="invite.accept",
        object_type="invitation", object_id=row["id"],
    )
    return {"user_id": user_id, "email": row["email"]}


def case_ids_for_user(conn, user_id: str) -> list[str]:
    rows = conn.execute(
        text(
            "SELECT cm.case_id FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "JOIN firm_memberships f ON f.user_id = cm.user_id AND f.firm_id = c.firm_id "
            "WHERE cm.user_id = :u AND cm.status = 'active' AND f.status = 'active' "
            "ORDER BY cm.created_at"
        ),
        {"u": user_id},
    ).fetchall()
    return [row[0] for row in rows]
