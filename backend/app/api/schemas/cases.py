"""Case request and response schemas."""

from pydantic import BaseModel, EmailStr, Field


class CaseSummary(BaseModel):
    id: str
    code: str
    name: str
    client_name: str
    firm_name: str
    my_role: str
    allowed_actions: list[str]


class CaseResponse(CaseSummary):
    pass


class CaseListResponse(BaseModel):
    items: list[CaseSummary]


class MemberView(BaseModel):
    id: str
    name: str
    email: str
    role: str
    status: str
    firm_role: str | None


class MemberListResponse(BaseModel):
    items: list[MemberView]


class AssignablePerson(BaseModel):
    id: str
    name: str
    email: str
    firm_role: str
    allowed_roles: list[str]


class AssignablePeopleResponse(BaseModel):
    items: list[AssignablePerson]


class RoleBody(BaseModel):
    role: str = Field(pattern="^(partner|editor|reviewer)$")


class ActivityEntry(BaseModel):
    ts: str
    actor: str
    action: str
    object_type: str | None
    object_id: str | None
    revision_id: str | None


class ActivityResponse(BaseModel):
    items: list[ActivityEntry]


class InvitationView(BaseModel):
    id: str
    email: str
    role: str
    expires_at: str
    state: str
    token: str | None = None


class InvitationListResponse(BaseModel):
    items: list[InvitationView]


class InvitationCreatedResponse(BaseModel):
    id: str
    token: str
    expires_in_hours: int


class InvitationEmailBody(BaseModel):
    email: EmailStr
