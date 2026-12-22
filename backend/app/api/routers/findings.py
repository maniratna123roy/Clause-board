"""Evidence routes: findings table, extraction, corrections, confirm, references."""

from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.schemas.evidence import (
    CorrectionBody,
    ExtractResponse,
    FindingsResponse,
    IdResponse,
    ReferenceReport,
)
from app.api.schemas.files import SourceBlocksResponse
from app.db import connection as db
from app.services import extraction as extraction_service
from app.services import files as files_service
from app.services import findings as findings_service
from app.services import references as references_service

router = APIRouter(tags=["evidence"])


@router.get("/cases/{case_id}/findings", operation_id="list_findings")
def list_findings(case_id: str, user: dict = Depends(current_user)) -> FindingsResponse:
    with db.read() as conn:
        return FindingsResponse(**findings_service.list_findings(conn, user["id"], case_id))


@router.post("/cases/{case_id}/findings/extract", operation_id="extract_findings")
def extract_findings(case_id: str, user: dict = Depends(current_user)) -> ExtractResponse:
    with db.write_tx() as conn:
        inserted = extraction_service.extract_findings(
            conn, actor_id=user["id"], case_id=case_id
        )
    return ExtractResponse(inserted=len(inserted))


@router.post("/findings/{finding_id}/correct", operation_id="correct_finding")
def correct_finding(
    finding_id: str, body: CorrectionBody, user: dict = Depends(current_user)
) -> IdResponse:
    with db.write_tx() as conn:
        correction_id = findings_service.add_correction(
            conn, actor_id=user["id"], finding_id=finding_id, value_raw=body.value_raw,
            reason=body.reason, field_key=body.field_key,
        )
    return IdResponse(id=correction_id)


@router.post("/findings/{finding_id}/confirm", operation_id="confirm_finding")
def confirm_finding(finding_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        findings_service.confirm_finding(conn, actor_id=user["id"], finding_id=finding_id)
    return {"ok": True}


@router.get(
    "/cases/{case_id}/references/check", operation_id="check_references"
)
def check_references(
    case_id: str, source: str, user: dict = Depends(current_user)
) -> ReferenceReport:
    with db.read() as conn:
        return ReferenceReport(
            **references_service.check_references_against(
                conn, user_id=user["id"], case_id=case_id, source_file_id=source
            )
        )


@router.get("/sources/{file_id}/blocks", operation_id="source_blocks_by_id")
def source_blocks_by_id(file_id: str, user: dict = Depends(current_user)) -> SourceBlocksResponse:
    from sqlalchemy import text

    from app.core.errors import NotFound

    with db.read() as conn:
        row = conn.execute(
            text("SELECT case_id FROM source_files WHERE id = :f"), {"f": file_id}
        ).first()
        if row is None:
            raise NotFound()
        items = files_service.source_blocks(conn, user["id"], row[0], file_id)
    return SourceBlocksResponse(items=items)
