"""Firm request schemas."""

from pydantic import BaseModel, EmailStr, Field


class FirmInvitationBody(BaseModel):
    email: EmailStr
    role: str = Field(pattern="^(partner|editor)$")


class FirmRoleBody(BaseModel):
    role: str = Field(pattern="^(partner|editor|guest)$")


class ClientBody(BaseModel):
    name: str = Field(min_length=2)


class FirmMemberView(BaseModel):
    id: str
    name: str
    email: str
    role: str
    status: str
    cases: int


class FirmDirectoryResponse(BaseModel):
    firm_id: str
    firm_name: str
    members: list[FirmMemberView]
    pending: list[dict]


class ClientView(BaseModel):
    id: str
    name: str


class ClientListResponse(BaseModel):
    items: list[ClientView]
