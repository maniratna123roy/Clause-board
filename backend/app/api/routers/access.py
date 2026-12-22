"""Invitation acceptance routes (firm and case invitations)."""

from fastapi import APIRouter, Response

from app.api.schemas.auth import InvitationAcceptBody, InvitationDetails
from app.db import connection as db
from app.security.sessions import COOKIE_NAME, create_session
from app.services import access as access_service

router = APIRouter(tags=["invitations"])


@router.get("/invitations/{token}", operation_id="invitation_details")
def invitation_details(token: str) -> InvitationDetails:
    with db.read() as conn:
        return InvitationDetails(**access_service.invitation_details(conn, token))


@router.post("/invitations/{token}/accept", operation_id="accept_invitation")
def accept_invitation(
    token: str, body: InvitationAcceptBody, response: Response
) -> dict:
    with db.write_tx() as conn:
        result = access_service.accept_invitation(
            conn, token=token, name=body.name, password=body.password
        )
        session_token_value = create_session(conn, result["user_id"])
    response.set_cookie(COOKIE_NAME, session_token_value, httponly=True, samesite="lax", path="/")
    return {"ok": True, "email": result["email"]}
