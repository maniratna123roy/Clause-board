"""Case reads, creation, members and assignment."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import current_user
from app.api.schemas.cases import (
    ActivityResponse,
    AssignablePeopleResponse,
    CaseListResponse,
    CaseResponse,
    InvitationCreatedResponse,
    InvitationEmailBody,
    InvitationListResponse,
    MemberListResponse,
    RoleBody,
)
from app.core.errors import Validation
from app.db import connection as db
from app.realtime.hub import hub
from app.security.authorize import authorize
from app.services import access
from app.services import audit as audit_service
from app.services import cases as cases_service

router = APIRouter(tags=["cases"])


class MemberRef(BaseModel):
    user_id: str
    role: str = Field(pattern="^(partner|editor|reviewer)$")


class CreateCaseBody(BaseModel):
    firm_id: str | None = None
    name: str = Field(min_length=2)
    client_id: str | None = None
    new_client_name: str | None = None
    code: str | None = None
    members: list[MemberRef] = Field(default_factory=list)


@router.get("/cases", operation_id="list_cases")
def list_cases(user: dict = Depends(current_user)) -> CaseListResponse:
    with db.read() as conn:
        return CaseListResponse(items=cases_service.list_cases(conn, user["id"]))


@router.post("/cases", operation_id="create_case")
def create_case(body: CreateCaseBody, user: dict = Depends(current_user)) -> CaseResponse:
    firm_id = body.firm_id
    if firm_id is None:
        with db.read() as conn:
            firm = cases_service.primary_firm(conn, user["id"])
        firm_id = firm
    if firm_id is None:
        raise Validation("Register a firm before creating a case.")
    with db.write_tx() as conn:
        case_id = cases_service.create_case(
            conn,
            actor_id=user["id"],
            firm_id=firm_id,
            name=body.name,
            client_id=body.client_id,
            new_client_name=body.new_client_name,
            code=body.code,
            members=[(m.user_id, m.role) for m in body.members],
        )
        role = cases_service.get_case(conn, user["id"], case_id)
    return CaseResponse(**role)


@router.get("/cases/{case_id}", operation_id="get_case")
def get_case(case_id: str, user: dict = Depends(current_user)) -> CaseResponse:
    with db.read() as conn:
        return CaseResponse(**cases_service.get_case(conn, user["id"], case_id))


@router.get("/cases/{case_id}/members", operation_id="list_case_members")
def list_case_members(case_id: str, user: dict = Depends(current_user)) -> MemberListResponse:
    with db.read() as conn:
        return MemberListResponse(items=access.list_members(conn, user["id"], case_id))


@router.put("/cases/{case_id}/members/{user_id}", operation_id="assign_case_member")
def assign_case_member(
    case_id: str, user_id: str, body: RoleBody, user: dict = Depends(current_user)
) -> MemberListResponse:
    with db.write_tx() as conn:
        access.assign_member(
            conn, actor_id=user["id"], case_id=case_id, user_id=user_id, role=body.role
        )
        items = access.list_members(conn, user["id"], case_id)
    return MemberListResponse(items=items)


@router.patch("/cases/{case_id}/members/{user_id}", operation_id="change_case_member_role")
def change_case_member_role(
    case_id: str, user_id: str, body: RoleBody, user: dict = Depends(current_user)
) -> MemberListResponse:
    with db.write_tx() as conn:
        access.change_role(
            conn, actor_id=user["id"], case_id=case_id, user_id=user_id, role=body.role
        )
        items = access.list_members(conn, user["id"], case_id)
    return MemberListResponse(items=items)


@router.delete("/cases/{case_id}/members/{user_id}", operation_id="remove_case_member")
def remove_case_member(
    case_id: str, user_id: str, user: dict = Depends(current_user)
) -> MemberListResponse:
    with db.write_tx() as conn:
        access.remove_member(
            conn, actor_id=user["id"], case_id=case_id, user_id=user_id
        )
        items = access.list_members(conn, user["id"], case_id)
    hub.disconnect_user_threadsafe(user_id, case_id)
    return MemberListResponse(items=items)


@router.get("/cases/{case_id}/assignable-people", operation_id="list_assignable_people")
def list_assignable_people(
    case_id: str, user: dict = Depends(current_user)
) -> AssignablePeopleResponse:
    with db.read() as conn:
        return AssignablePeopleResponse(items=access.assignable_people(conn, user["id"], case_id))


@router.post("/cases/{case_id}/invitations", operation_id="create_case_invitation")
def create_case_invitation(
    case_id: str, body: InvitationEmailBody, user: dict = Depends(current_user)
) -> InvitationCreatedResponse:
    with db.write_tx() as conn:
        token, invitation_id = access.create_case_invitation(
            conn, actor_id=user["id"], case_id=case_id, email=body.email
        )
    return InvitationCreatedResponse(
        id=invitation_id, token=token, expires_in_hours=access.INVITE_TTL_HOURS
    )


@router.get("/cases/{case_id}/invitations", operation_id="list_case_invitations")
def list_case_invitations(
    case_id: str, user: dict = Depends(current_user)
) -> InvitationListResponse:
    with db.read() as conn:
        return InvitationListResponse(items=access.list_case_invitations(conn, user["id"], case_id))


@router.delete(
    "/cases/{case_id}/invitations/{invitation_id}", operation_id="revoke_case_invitation"
)
def revoke_case_invitation(
    case_id: str, invitation_id: str, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        access.revoke_invitation(
            conn, actor_id=user["id"], case_id=case_id, invitation_id=invitation_id
        )
    return {"ok": True}


@router.get("/cases/{case_id}/activity", operation_id="list_case_activity")
def list_case_activity(
    case_id: str, user: dict = Depends(current_user)
) -> ActivityResponse:

    with db.read() as conn:
        authorize(conn, user["id"], case_id, "case.view")
        return ActivityResponse(items=audit_service.case_activity(conn, case_id))
