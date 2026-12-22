"""File and folder request schemas."""

from pydantic import BaseModel


class FolderBody(BaseModel):
    name: str
    parent_id: str | None = None


class FolderPatch(BaseModel):
    name: str | None = None
    parent_id: str | None = None


class FilePatch(BaseModel):
    filename: str | None = None
    folder_id: str | None = None


class FolderView(BaseModel):
    id: str
    parent_id: str | None
    name: str


class FileView(BaseModel):
    id: str
    folder_id: str | None
    filename: str
    logical_source_id: str
    source_revision: int
    status: str
    mime: str
    size: int
    created_at: str


class TreeResponse(BaseModel):
    folders: list[FolderView]
    files: list[FileView]


class SearchResult(BaseModel):
    file_id: str
    title: str
    snippet: str


class SearchResponse(BaseModel):
    items: list[SearchResult]


class SourceBlockView(BaseModel):
    idx: int
    page: int
    type: str
    text: str
    block_id: str | None = None


class SourceBlocksResponse(BaseModel):
    items: list[SourceBlockView]


class ReplacedSourceResponse(BaseModel):
    file_id: str
