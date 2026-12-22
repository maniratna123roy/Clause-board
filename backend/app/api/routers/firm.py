"""Firm routes: directory, invitations, member management, clients."""

from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.schemas.cases import InvitationCreatedResponse, InvitationListResponse
from app.api.schemas.firm import (
    ClientBody,
    ClientListResponse,
    ClientView,
    FirmDirectoryResponse,
    FirmInvitationBody,
    FirmRoleBody,
)
from app.core.errors import Validation
from app.db import connection as db
from app.realtime.hub import hub
from app.services import firm as firm_service

router = APIRouter(prefix="/firm", tags=["firm"])


def _firm_id(conn, user_id: str) -> str:
    firm = firm_service.firm_for_user(conn, user_id)
    if firm is None:
        raise Validation("You need a firm membership to use this area.")
    return firm["id"]


@router.get("", operation_id="firm_directory")
def firm_directory(user: dict = Depends(current_user)) -> FirmDirectoryResponse:
    with db.read() as conn:
        firm_id = _firm_id(conn, user["id"])
        firm = firm_service.firm_for_user(conn, user["id"])
        directory = firm_service.directory(conn, user["id"], firm_id)
        return FirmDirectoryResponse(
            firm_id=firm_id,
            firm_name=firm["name"],
            members=directory["members"],
            pending=directory["pending"],
        )


@router.post("/invitations", operation_id="create_firm_invitation")
def create_firm_invitation(
    body: FirmInvitationBody, user: dict = Depends(current_user)
) -> InvitationCreatedResponse:
    with db.write_tx() as conn:
        firm_id = _firm_id(conn, user["id"])
        token, invitation_id = firm_service.invite_to_firm(
            conn, actor_id=user["id"], firm_id=firm_id, email=body.email, role=body.role
        )
    return InvitationCreatedResponse(
        id=invitation_id, token=token, expires_in_hours=firm_service.INVITE_TTL_HOURS
    )


@router.get("/invitations", operation_id="list_firm_invitations")
def list_firm_invitations(user: dict = Depends(current_user)) -> InvitationListResponse:
    with db.read() as conn:
        firm_id = _firm_id(conn, user["id"])
        items = firm_service.list_invitations(conn, user["id"], firm_id)
        return InvitationListResponse(items=items)


@router.patch("/members/{user_id}", operation_id="change_firm_member_role")
def change_firm_member_role(
    user_id: str, body: FirmRoleBody, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        firm_id = _firm_id(conn, user["id"])
        firm_service.change_firm_role(
            conn, actor_id=user["id"], firm_id=firm_id, user_id=user_id, role=body.role
        )
    return {"ok": True}


@router.delete("/members/{user_id}", operation_id="deactivate_firm_member")
def deactivate_firm_member(user_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        firm_id = _firm_id(conn, user["id"])
        firm_service.deactivate_member(
            conn, actor_id=user["id"], firm_id=firm_id, user_id=user_id
        )
    hub.disconnect_user_threadsafe(user_id, None)
    return {"ok": True}


@router.get("/clients", operation_id="list_firm_clients")
def list_firm_clients(user: dict = Depends(current_user)) -> ClientListResponse:
    with db.read() as conn:
        firm_id = _firm_id(conn, user["id"])
        items = firm_service.list_clients(conn, user["id"], firm_id)
    return ClientListResponse(items=[ClientView(**item) for item in items])


@router.post("/clients", operation_id="create_firm_client")
def create_firm_client(
    body: ClientBody, user: dict = Depends(current_user)
) -> ClientView:
    with db.write_tx() as conn:
        firm_id = _firm_id(conn, user["id"])
        client_id = firm_service.create_client(
            conn, actor_id=user["id"], firm_id=firm_id, name=body.name
        )
    return ClientView(id=client_id, name=body.name)
