"""Opaque session tokens: only the SHA-256 of the token is stored."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import text

from app.core.config import get_settings

COOKIE_NAME = "cw_session"


def new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_session(conn, user_id: str) -> str:
    token, token_hash = new_token()
    ttl = get_settings().session_ttl_hours
    expires = datetime.now(UTC) + timedelta(hours=ttl)
    conn.execute(
        text("INSERT INTO sessions (id, user_id, token_hash, expires_at) VALUES (:id, :u, :h, :e)"),
        {"id": secrets.token_hex(8), "u": user_id, "h": token_hash,
         "e": expires.strftime("%Y-%m-%dT%H:%M:%SZ")},
    )
    return token


def user_for_token(conn, token: str | None) -> dict | None:
    if not token:
        return None
    row = conn.execute(
        text(
            "SELECT u.id, u.email, u.name FROM sessions s JOIN users u ON u.id = s.user_id "
            "WHERE s.token_hash = :h AND s.revoked_at IS NULL AND s.expires_at > :now"
        ),
        {"h": hash_token(token), "now": _now()},
    ).first()
    return None if row is None else dict(row._mapping)


def revoke_session(conn, token: str) -> None:
    conn.execute(
        text("UPDATE sessions SET revoked_at = :now WHERE token_hash = :h AND revoked_at IS NULL"),
        {"now": _now(), "h": hash_token(token)},
    )
