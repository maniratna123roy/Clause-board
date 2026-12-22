"""Review and merge schemas."""

from pydantic import BaseModel, Field


class CreateReviewBody(BaseModel):
    document_id: str
    source_branch_id: str
    target_branch_id: str
    due_at: str | None = None


class ReviewSummary(BaseModel):
    id: str
    document_id: str
    document_title: str
    state: str
    source_branch_id: str
    source_branch_name: str
    target_branch_id: str
    target_branch_name: str
    requested_by_name: str | None
    merged_revision_id: str | None
    created_at: str
    updated_at: str
    active_approval: dict | None = None


class ReviewListResponse(BaseModel):
    items: list[ReviewSummary]


class PreviewView(BaseModel):
    id: str
    preview_no: int
    base_rev_id: str
    source_rev_id: str
    target_rev_id: str
    result_hash: str
    blocks: list[dict]
    conflicts: list[dict]
    resolutions: dict
    status: str


class PreviewSummary(BaseModel):
    id: str
    preview_no: int
    status: str
    result_hash: str
    source_rev_id: str
    target_rev_id: str
    base_rev_id: str
    created_at: str


class ApprovalView(BaseModel):
    id: str
    review_id: str
    preview_id: str
    approver_id: str | None
    base_rev_id: str
    source_rev_id: str
    target_rev_id: str
    result_hash: str
    status: str
    superseded_reason: str | None = None
    approver_name: str | None = None
    created_at: str | None = None


class ReviewEventView(BaseModel):
    id: str
    actor_id: str | None
    actor_name: str | None
    kind: str
    meta: dict | None
    created_at: str


class ReviewDetail(BaseModel):
    id: str
    case_id: str
    document_id: str
    document_title: str
    state: str
    source_branch_id: str
    source_branch_name: str
    target_branch_id: str
    target_branch_name: str
    requested_by_name: str | None
    due_at: str | None
    merged_revision_id: str | None
    created_at: str
    updated_at: str
    preview: PreviewView | None
    previews: list[PreviewSummary]
    active_approval: ApprovalView | None
    approval_history: list[ApprovalView]
    events: list[ReviewEventView]
    safe_to_merge: bool
    stale_approval_message: str


class ResolutionItem(BaseModel):
    block_id: str
    choice: str = Field(pattern="^(ours|theirs|custom)$")
    custom_text: str | None = None
    reason: str = Field(min_length=1)


class ResolveBody(BaseModel):
    preview_id: str
    resolutions: list[ResolutionItem]


class ApproveBody(BaseModel):
    preview_id: str


class ReviewCommentBody(BaseModel):
    body: str = Field(min_length=1)


class MergeResponse(BaseModel):
    review_id: str
    revision_id: str
    already_merged: bool


class InvariantsResponse(BaseModel):
    ok: bool
    issues: list[str]
