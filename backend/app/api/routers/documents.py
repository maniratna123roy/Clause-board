"""Documents: import, read, branches, revisions, restore, export, edits, conflicts."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text

from app.api.deps import current_user
from app.api.schemas.documents import (
    BranchListResponse,
    BranchView,
    ConflictListResponse,
    ConflictView,
    CreateBranchBody,
    DiffResponse,
    DocumentListResponse,
    DocumentResponse,
    EditResult,
    ImportAsDocumentBody,
    ImportDocumentResponse,
    OpRequest,
    ResolveConflictBody,
    RevisionDetail,
    RevisionIdResponse,
    RevisionListResponse,
    SaveVersionBody,
)
from app.core.errors import AppError, NotFound
from app.db import connection as db
from app.realtime.hub import hub
from app.services import documents as documents_service
from app.services import edits as edits_service
from app.services import revisions
from app.services import revisions as revisions_service

router = APIRouter(tags=["documents"])


def _file_case(file_id: str) -> str:
    with db.read() as conn:
        row = conn.execute(
            text("SELECT case_id FROM source_files WHERE id = :f"), {"f": file_id}
        ).first()
    if row is None:
        raise NotFound()
    return row[0]


@router.post("/files/{file_id}/import-as-document", operation_id="import_as_document")
def import_as_document(
    file_id: str, body: ImportAsDocumentBody, user: dict = Depends(current_user)
) -> ImportDocumentResponse:
    case_id = _file_case(file_id)
    with db.write_tx() as conn:
        result = documents_service.import_as_document(
            conn, actor_id=user["id"], case_id=case_id, file_id=file_id, title=body.title
        )
    return ImportDocumentResponse(**result)


@router.get("/cases/{case_id}/documents", operation_id="list_documents")
def list_documents(case_id: str, user: dict = Depends(current_user)) -> DocumentListResponse:
    with db.read() as conn:
        return DocumentListResponse(
            items=documents_service.list_documents(conn, user["id"], case_id)
        )


@router.get("/documents/{document_id}", operation_id="get_document")
def get_document(
    document_id: str, branch: str | None = None, user: dict = Depends(current_user)
) -> DocumentResponse:
    with db.read() as conn:
        return DocumentResponse(
            **documents_service.get_document(conn, user["id"], document_id, branch)
        )


@router.get("/documents/{document_id}/branches", operation_id="list_branches")
def list_branches(
    document_id: str, user: dict = Depends(current_user)
) -> BranchListResponse:
    with db.read() as conn:
        return BranchListResponse(
            items=documents_service.list_branches(conn, user["id"], document_id)
        )


@router.post("/documents/{document_id}/branches", operation_id="create_branch")
def create_branch(
    document_id: str, body: CreateBranchBody, user: dict = Depends(current_user)
) -> BranchView:
    with db.write_tx() as conn:
        result = documents_service.create_branch(
            conn, actor_id=user["id"], document_id=document_id, name=body.name,
            from_revision_id=body.from_revision_id,
        )
    return BranchView(**result)


@router.get("/documents/{document_id}/revisions", operation_id="list_revisions")
def list_revisions(
    document_id: str, branch: str | None = None, user: dict = Depends(current_user)
) -> RevisionListResponse:
    with db.read() as conn:
        items = documents_service.list_revisions(conn, user["id"], document_id, branch)
    return RevisionListResponse(items=items)


@router.get("/revisions/{revision_id}", operation_id="get_revision")
def get_revision(revision_id: str, user: dict = Depends(current_user)) -> RevisionDetail:
    with db.read() as conn:
        return RevisionDetail(**documents_service.get_revision(conn, user["id"], revision_id))


@router.get("/revisions/{from_id}/diff/{to_id}", operation_id="diff_revisions")
def diff_revisions(
    from_id: str, to_id: str, user: dict = Depends(current_user)
) -> DiffResponse:
    with db.read() as conn:
        return DiffResponse(**revisions_service.diff_revisions(conn, user["id"], from_id, to_id))


@router.post(
    "/documents/{document_id}/branches/{branch_id}/save-version",
    operation_id="save_version",
)
def save_version(
    document_id: str, branch_id: str, body: SaveVersionBody,
    user: dict = Depends(current_user),
) -> RevisionIdResponse:
    with db.write_tx() as conn:
        revision_id = documents_service.save_version(
            conn, actor_id=user["id"], document_id=document_id, branch_id=branch_id,
            note=body.note,
        )
    return RevisionIdResponse(revision_id=revision_id)


@router.post("/revisions/{revision_id}/restore", operation_id="restore_revision")
def restore_revision(
    revision_id: str, user: dict = Depends(current_user)
) -> RevisionIdResponse:
    with db.write_tx() as conn:
        new_id = revisions_service.restore_revision(
            conn, actor_id=user["id"], revision_id=revision_id
        )
    return RevisionIdResponse(revision_id=new_id)


@router.get("/documents/{document_id}/export", operation_id="export_document")
def export_document(
    document_id: str, revision_id: str | None = None,
    user: dict = Depends(current_user),
) -> Response:
    with db.write_tx() as conn:
        filename, data, approved = documents_service.export_document(
            conn, user_id=user["id"], document_id=document_id, revision_id=revision_id
        )
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Export-Approved": "true" if approved else "false",
        },
    )


@router.post(
    "/documents/{document_id}/branches/{branch_id}/ops", operation_id="apply_edit"
)
def apply_edit(
    document_id: str, branch_id: str, body: OpRequest, user: dict = Depends(current_user)
) -> EditResult:
    try:
        with db.write_tx() as conn:
            result = edits_service.apply_edit(
                conn=conn, user_id=user["id"], document_id=document_id,
                branch_id=branch_id, op=body.model_dump(),
            )
    except AppError as exc:
        if exc.status_code == 404:
            edits_service.record_rejected_access(
                user_id=user["id"], document_id=document_id
            )
        raise
    if result["outcome"] == "conflict":
        hub.publish(
            document_id, branch_id,
            {"type": "conflict", "conflict_id": result.get("conflict_id"),
             "block_id": body.block_id, "op_id": result.get("op_id")},
        )
    else:
        hub.publish(
            document_id, branch_id,
            {"type": "remote_op", "revision_id": result.get("revision_id"),
             "author": user["name"], "author_id": user["id"],
             "op_id": result.get("op_id"), "op_type": body.type,
             "block_id": body.block_id},
        )
    return EditResult(**result)


@router.get(
    "/documents/{document_id}/branches/{branch_id}/conflicts",
    operation_id="list_conflicts",
)
def list_conflicts(
    document_id: str, branch_id: str, status: str = "open",
    user: dict = Depends(current_user),
) -> ConflictListResponse:
    with db.read() as conn:
        rows = edits_service.list_conflicts(
            conn, user["id"], document_id, branch_id, status=status
        )
    return ConflictListResponse(items=[ConflictView(**row) for row in rows])


@router.post("/conflicts/{conflict_id}/resolve", operation_id="resolve_conflict")
def resolve_conflict(
    conflict_id: str, body: ResolveConflictBody, user: dict = Depends(current_user)
) -> RevisionIdResponse:
    with db.write_tx() as conn:
        row = conn.execute(
            text(
                "SELECT c.branch_id, b.document_id FROM conflicts c "
                "JOIN branches b ON b.id = c.branch_id WHERE c.id = :c"
            ),
            {"c": conflict_id},
        ).first()
        revision_id = edits_service.resolve_conflict(
            conn, actor_id=user["id"], conflict_id=conflict_id, choice=body.choice,
            custom_text=body.custom_text, reason=body.reason,
        )
    if row is not None:
        hub.publish(
            row[1], row[0],
            {"type": "remote_op", "revision_id": revision_id, "author": user["name"],
             "author_id": user["id"], "op_type": "conflict_resolved"},
        )
    return RevisionIdResponse(revision_id=revision_id)


_ = revisions  # used by type checkers for helper references
