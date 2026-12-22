"""Files: tree, folders, upload, rename/move, preview/download, replacement, search."""

import uuid

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy import text

from app.api.deps import current_user
from app.api.schemas.files import (
    FilePatch,
    FolderBody,
    FolderPatch,
    ReplacedSourceResponse,
    SearchResponse,
    SourceBlocksResponse,
    TreeResponse,
)
from app.core.errors import NotFound, Validation
from app.db import connection as db
from app.services import files as files_service
from app.services import search as search_service

router = APIRouter(tags=["files"])

DOCX_MIME = files_service.DOCX_MIME


@router.get("/cases/{case_id}/tree", operation_id="case_tree")
def case_tree(case_id: str, user: dict = Depends(current_user)) -> TreeResponse:
    with db.read() as conn:
        return TreeResponse(**files_service.tree(conn, user["id"], case_id))


@router.post("/cases/{case_id}/folders", operation_id="create_folder")
def create_folder(
    case_id: str, body: FolderBody, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        folder_id = files_service.create_folder(
            conn, actor_id=user["id"], case_id=case_id,
            name=body.name, parent_id=body.parent_id,
        )
    return {"id": folder_id}


@router.patch("/folders/{folder_id}", operation_id="move_folder")
def move_folder(
    folder_id: str, body: FolderPatch, user: dict = Depends(current_user)
) -> dict:
    case_id = _folder_case(folder_id)
    with db.write_tx() as conn:
        files_service.move_folder(
            conn, actor_id=user["id"], case_id=case_id, folder_id=folder_id,
            name=body.name, parent_id=body.parent_id,
        )
    return {"ok": True}


def _folder_case(folder_id: str) -> str:
    with db.read() as conn:
        row = conn.execute(
            text("SELECT case_id FROM folders WHERE id = :f"), {"f": folder_id}
        ).first()
    if row is None:
        raise NotFound()
    return row[0]


@router.post("/cases/{case_id}/files", operation_id="upload_file")
async def upload_file(
    case_id: str,
    file: UploadFile = File(...),
    folder_id: str | None = Form(default=None),
    logical_source_id: str | None = Form(default=None),
    user: dict = Depends(current_user),
) -> dict:
    data = await file.read()
    if len(data) > _max_bytes():
        raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")
    logical = logical_source_id or f"SRC-{uuid.uuid4().hex[:12].upper()}"
    with db.write_tx() as conn:
        file_id = files_service.store_file(
            conn, actor_id=user["id"], case_id=case_id, folder_id=folder_id,
            filename=file.filename or "upload.docx", data=data,
            logical_source_id=logical,
        )
    return {"id": file_id}


def _max_bytes() -> int:
    from app.core.config import get_settings

    return get_settings().max_upload_mb * 1024 * 1024


@router.patch("/files/{file_id}", operation_id="rename_file")
def rename_file(
    file_id: str, body: FilePatch, user: dict = Depends(current_user)
) -> dict:
    case_id = _file_case(file_id)
    with db.write_tx() as conn:
        files_service.rename_file(
            conn, actor_id=user["id"], case_id=case_id, file_id=file_id,
            filename=body.filename, folder_id=body.folder_id,
        )
    return {"ok": True}


def _file_case(file_id: str) -> str:
    with db.read() as conn:
        row = conn.execute(
            text("SELECT case_id FROM source_files WHERE id = :f"), {"f": file_id}
        ).first()
    if row is None:
        raise NotFound()
    return row[0]


@router.get("/cases/{case_id}/files/{file_id}/preview", operation_id="preview_file")
def preview_file(case_id: str, file_id: str, user: dict = Depends(current_user)) -> Response:
    with db.read() as conn:
        row, data = files_service.open_for_read(
            conn, user["id"], case_id, file_id, download=False
        )
    return _file_response(row, data, inline=True)


@router.get("/cases/{case_id}/files/{file_id}/download", operation_id="download_file")
def download_file(case_id: str, file_id: str, user: dict = Depends(current_user)) -> Response:
    with db.read() as conn:
        row, data = files_service.open_for_read(
            conn, user["id"], case_id, file_id, download=True
        )
    return _file_response(row, data, inline=False)


def _file_response(row: dict, data: bytes, inline: bool) -> Response:
    disposition = "inline" if inline else "attachment"
    return Response(
        content=data,
        media_type=row["mime"],
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'{disposition}; filename="{row["filename"]}"',
        },
    )


@router.post(
    "/cases/{case_id}/sources/{logical_source_id}/revisions",
    operation_id="replace_source",
)
async def replace_source(
    case_id: str,
    logical_source_id: str,
    file: UploadFile = File(...),
    user: dict = Depends(current_user),
) -> ReplacedSourceResponse:
    data = await file.read()
    if len(data) > _max_bytes():
        raise Validation("Only .docx and .pdf files up to 10 MB can be uploaded.")
    with db.write_tx() as conn:
        new_id = files_service.replace_source(
            conn, actor_id=user["id"], case_id=case_id,
            logical_source_id=logical_source_id, filename=file.filename or "revision.docx",
            data=data,
        )
    return ReplacedSourceResponse(file_id=new_id)


@router.get("/cases/{case_id}/search", operation_id="search_case")
def search_case(
    case_id: str, q: str = "", user: dict = Depends(current_user)
) -> SearchResponse:
    with db.read() as conn:
        return SearchResponse(items=search_service.search_case(conn, user["id"], case_id, q))


@router.get("/cases/{case_id}/sources/{file_id}/blocks", operation_id="source_blocks")
def source_blocks(
    case_id: str, file_id: str, user: dict = Depends(current_user)
) -> SourceBlocksResponse:
    with db.read() as conn:
        return SourceBlocksResponse(
            items=files_service.source_blocks(conn, user["id"], case_id, file_id)
        )
