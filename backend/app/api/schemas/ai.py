"""AI suggestion and case-context schemas."""

from pydantic import BaseModel, Field


class RewriteBody(BaseModel):
    case_id: str
    document_id: str
    branch_id: str
    block_id: str
    start: int = 0
    end: int = 0
    instruction: str = Field(min_length=1)
    context_item_ids: list[str] = Field(default_factory=list)
    scenario: str = "NORMAL"


class AiReplyView(BaseModel):
    reply_id: str
    body: str
    disposition: str
    created_at: str


class AiRequestView(BaseModel):
    id: str
    case_id: str
    document_id: str
    branch_id: str
    user_id: str | None
    status: str
    outcome: str | None
    error_code: str | None
    progress: str | None
    scenario: str | None
    selection: dict
    instruction: str
    context_refs: list[dict]
    current_attempt_id: str | None
    result_revision_id: str | None
    created_at: str
    updated_at: str
    reply: AiReplyView | None = None


class AiRequestListResponse(BaseModel):
    items: list[AiRequestView]


class FeedbackBody(BaseModel):
    rating: str = Field(pattern="^(up|down)$")
    note: str | None = None


class ContextBody(BaseModel):
    body: str = Field(min_length=1)
    source_file_id: str | None = None
    source_block_id: str | None = None


class ContextUpdateBody(BaseModel):
    body: str = Field(min_length=1)


class ContextView(BaseModel):
    id: str
    case_id: str
    body: str
    source_file_id: str | None
    source_filename: str | None
    source_block_id: str | None
    version: int
    created_by_name: str | None
    created_at: str
    updated_at: str


class ContextListResponse(BaseModel):
    items: list[ContextView]


class ReleaseBody(BaseModel):
    request_id: str
    duplicate: bool = False


class HoldBody(BaseModel):
    hold: bool
