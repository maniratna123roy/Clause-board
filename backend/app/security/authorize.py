"""The single authorization choke point for case- and firm-level decisions."""

from sqlalchemy import text

from app.core.errors import Forbidden, NotFound
from app.security.permissions import FIRM_PERMISSIONS, PERMISSIONS


def authorize(conn, user_id: str, case_id: str, action: str) -> str:
    row = conn.execute(
        text(
            "SELECT cm.role FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "JOIN firm_memberships f ON f.user_id = cm.user_id AND f.firm_id = c.firm_id "
            "WHERE cm.user_id = :uid AND cm.case_id = :cid "
            "AND cm.status = 'active' AND f.status = 'active'"
        ),
        {"uid": user_id, "cid": case_id},
    ).first()
    if row is None:
        raise NotFound()
    role = row[0]
    if action not in PERMISSIONS.get(role, set()):
        raise Forbidden(action)
    return role


def authorize_firm(conn, user_id: str, firm_id: str, action: str) -> str:
    row = conn.execute(
        text(
            "SELECT role FROM firm_memberships "
            "WHERE user_id = :uid AND firm_id = :fid AND status = 'active'"
        ),
        {"uid": user_id, "fid": firm_id},
    ).first()
    if row is None:
        raise NotFound()
    role = row[0]
    if action not in FIRM_PERMISSIONS.get(role, set()):
        raise Forbidden(action)
    return role
