"""Auth routes: login, logout, me, firm self-registration."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text

from app.api.deps import current_user, session_token
from app.api.schemas.auth import LoginRequest, MeResponse, RegisterFirmRequest
from app.core.errors import Unauthorized
from app.db import connection as db
from app.security.passwords import verify_password
from app.security.sessions import (
    COOKIE_NAME,
    create_session,
    revoke_session,
    user_for_token,
)
from app.services import access, firm
from app.services import audit as audit_service

router = APIRouter(tags=["auth"])


def _cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME, token, httponly=True, samesite="lax", path="/"
    )


def build_me(conn, user_id: str) -> dict:
    firm_row = conn.execute(
        text(
            "SELECT f.id, f.name, fm.role FROM firm_memberships fm "
            "JOIN firms f ON f.id = fm.firm_id "
            "WHERE fm.user_id = :u AND fm.status = 'active' LIMIT 1"
        ),
        {"u": user_id},
    ).first()
    role = (
        "reviewer" if firm_row and firm_row[2] == "guest"
        else (firm_row[2] if firm_row else None)
    )
    return {
        "id": user_id,
        "firm_id": firm_row[0] if firm_row else None,
        "firm_name": firm_row[1] if firm_row else None,
        "role": role,
        "case_ids": access.case_ids_for_user(conn, user_id),
    }


def _me_response(conn, user: dict) -> MeResponse:
    me = build_me(conn, user["id"])
    me.update({"name": user["name"], "email": user["email"]})
    if me["role"] is None:
        me["role"] = "deactivated"
    return MeResponse(**me)


@router.post("/auth/login", operation_id="login")
def login(body: LoginRequest, response: Response) -> MeResponse:
    with db.write_tx() as conn:
        row = conn.execute(
            text("SELECT id, name, email, password_hash FROM users "
                 "WHERE email = :e COLLATE NOCASE"),
            {"e": body.email},
        ).first()
        if row is None or not verify_password(row[3], body.password):
            raise Unauthorized("Email or password is incorrect.")
        token = create_session(conn, row[0])
        audit_service.record(
            conn, actor_id=row[0], case_id=None, action="auth.login",
            object_type="user", object_id=row[0],
        )
        user = {"id": row[0], "name": row[1], "email": row[2]}
        me = _me_response(conn, user)
    _cookie(response, token)
    return me


@router.post("/auth/logout", operation_id="logout")
def logout(response: Response, token: str | None = Depends(session_token)) -> dict:
    if token:
        with db.write_tx() as conn:
            user = user_for_token(conn, token)
            revoke_session(conn, token)
            if user is not None:
                audit_service.record(
                    conn, actor_id=user["id"], case_id=None, action="auth.logout",
                    object_type="user", object_id=user["id"],
                )
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me", operation_id="me")
def me(user: dict = Depends(current_user)) -> MeResponse:
    with db.read() as conn:
        return _me_response(conn, user)


@router.post("/auth/register-firm", operation_id="register_firm")
def register_firm(body: RegisterFirmRequest, response: Response) -> MeResponse:
    prefix = "".join(w[0] for w in body.firm_name.split() if w[0]).upper()[:4] or "CB"
    with db.write_tx() as conn:
        _firm_id, user_id = firm.register_firm(
            conn,
            firm_name=body.firm_name,
            code_prefix=prefix,
            partner_name=body.name,
            partner_email=body.email,
            partner_password=body.password,
        )
        token = create_session(conn, user_id)
        user = {"id": user_id, "name": body.name, "email": body.email}
        payload = _me_response(conn, user)
    _cookie(response, token)
    return payload
