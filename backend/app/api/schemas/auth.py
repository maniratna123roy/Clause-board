"""Auth request and response schemas."""

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class RegisterFirmRequest(BaseModel):
    firm_name: str = Field(min_length=2)
    name: str = Field(min_length=2)
    email: EmailStr
    password: str = Field(min_length=8)


class MeResponse(BaseModel):
    id: str
    name: str
    email: str
    firm_id: str | None
    firm_name: str | None
    role: str
    case_ids: list[str]


class InvitationDetails(BaseModel):
    kind: str
    email: str
    role: str
    firm_name: str | None
    case_name: str | None
    needs_account: bool


class InvitationAcceptBody(BaseModel):
    name: str | None = None
    password: str | None = Field(default=None, min_length=8)
