"""Evidence, comment and source-reference schemas."""

from pydantic import BaseModel, Field


class CommentCreateBody(BaseModel):
    anchor_block_id: str
    quote: str = Field(min_length=1)
    body: str = Field(min_length=1)
    prefix: str | None = None
    suffix: str | None = None


class CommentReplyBody(BaseModel):
    body: str = Field(min_length=1)


class CommentView(BaseModel):
    id: str
    case_id: str
    document_id: str
    branch_id: str
    anchor_block_id: str
    anchor_start: int | None
    anchor_end: int | None
    anchor_quote: str
    anchor_prefix: str | None
    anchor_suffix: str | None
    created_revision_id: str | None
    location_status: str
    author_id: str | None
    author_name: str | None
    body: str
    status: str
    parent_id: str | None
    created_at: str


class CommentListResponse(BaseModel):
    items: list[CommentView]


class FindingRow(BaseModel):
    id: str
    field_key: str
    origin: str
    provenance: str
    kind: str
    value_raw: str
    value_norm: str
    source_file_id: str | None
    source_filename: str | None
    source_revision: int | None
    source_version: str
    source_block_id: str | None
    quote: str | None
    quote_start: int | None
    quote_end: int | None
    author_name: str | None
    reason: str | None
    approval: str
    confirmed: bool
    created_at: str


class FindingField(BaseModel):
    field_key: str
    label: str
    status: str
    rows: list[FindingRow]


class FindingsResponse(BaseModel):
    fields: list[FindingField]


class ExtractResponse(BaseModel):
    inserted: int


class CorrectionBody(BaseModel):
    value_raw: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    field_key: str | None = None


class IdResponse(BaseModel):
    id: str


class ReferenceItem(BaseModel):
    kind: str
    id: str
    quote: str
    status: str
    where: str | None
    note: str


class ReferenceReport(BaseModel):
    source_file_id: str
    items: list[ReferenceItem]
