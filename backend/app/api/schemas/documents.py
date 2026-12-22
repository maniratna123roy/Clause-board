"""Document, revision, diff, edit and conflict schemas."""

from pydantic import BaseModel, Field


class BlockSpan(BaseModel):
    t: str
    marks: list[str] | None = None


class BlockView(BaseModel):
    id: str
    type: str
    content: list[BlockSpan]
    level: int | None = None
    list: str | None = None
    depth: int | None = None


class BranchView(BaseModel):
    id: str
    name: str
    head_revision_id: str | None
    created_from_revision_id: str | None


class BranchListResponse(BaseModel):
    items: list[BranchView]


class DocumentSummary(BaseModel):
    id: str
    title: str
    folder_id: str | None
    origin_source_file_id: str | None
    created_at: str
    main_branch_id: str | None
    head_revision_id: str | None
    revision_count: int


class DocumentListResponse(BaseModel):
    items: list[DocumentSummary]


class DocumentResponse(BaseModel):
    id: str
    case_id: str
    title: str
    origin_source_file_id: str | None
    main_branch_id: str
    branch: BranchView
    head_revision_id: str | None
    content_hash: str
    blocks: list[BlockView]
    branches: list[BranchView]
    import_warnings: dict
    my_role: str
    allowed_actions: list[str]


class ImportAsDocumentBody(BaseModel):
    title: str | None = None


class ImportDocumentResponse(BaseModel):
    document_id: str
    branch_id: str
    revision_id: str
    warnings: dict


class CreateBranchBody(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    from_revision_id: str


class SaveVersionBody(BaseModel):
    note: str | None = None


class RevisionIdResponse(BaseModel):
    revision_id: str


class RevisionSummary(BaseModel):
    id: str
    document_id: str
    branch_id: str
    branch_name: str
    kind: str
    author_id: str | None
    author_name: str | None
    note: str | None
    content_hash: str
    created_at: str
    parents: list[str]


class RevisionListResponse(BaseModel):
    items: list[RevisionSummary]


class RevisionDetail(RevisionSummary):
    blocks: list[BlockView]
    case_id: str


class DiffSegment(BaseModel):
    t: str
    mark: str


class DiffBlock(BaseModel):
    block_id: str
    change: str
    old_text: str
    new_text: str
    segments: list[DiffSegment]


class DiffResponse(BaseModel):
    from_revision_id: str
    to_revision_id: str
    blocks: list[DiffBlock]


class OpRequest(BaseModel):
    op_id: str = Field(min_length=1)
    base_revision_id: str | None = None
    client_id: str | None = None
    type: str
    block_id: str | None = None
    payload: dict = Field(default_factory=dict)


class EditResult(BaseModel):
    op_id: str
    revision_id: str | None
    outcome: str
    conflict_id: str | None


class ConflictView(BaseModel):
    id: str
    branch_id: str
    block_id: str
    base_text: str | None
    server_text: str | None
    client_text: str | None
    client_user_id: str | None
    client_name: str | None = None
    status: str
    resolved_by: str | None = None
    resolution_text: str | None = None
    reason: str | None = None
    resolved_revision_id: str | None = None
    created_at: str
    resolved_at: str | None = None


class ConflictListResponse(BaseModel):
    items: list[ConflictView]


class ResolveConflictBody(BaseModel):
    choice: str = Field(pattern="^(mine|theirs|custom)$")
    custom_text: str | None = None
    reason: str = Field(min_length=1)
