"""AI routes: rewrite requests, decisions, feedback, case context."""

from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.schemas.ai import (
    AiRequestListResponse,
    AiRequestView,
    ContextBody,
    ContextListResponse,
    ContextUpdateBody,
    ContextView,
    FeedbackBody,
    RewriteBody,
)
from app.db import connection as db
from app.realtime.hub import hub
from app.services import ai as ai_service

router = APIRouter(tags=["ai"])


def _publish(conn, request_id: str, user: dict) -> None:
    row = conn.execute(
        __import__("sqlalchemy").text(
            "SELECT document_id, branch_id, status, progress FROM ai_requests WHERE id = :i"
        ),
        {"i": request_id},
    ).first()
    if row is not None:
        hub.publish(
            row[0], row[1],
            {"type": "ai_progress", "request_id": request_id, "status": row[2],
             "progress": row[3], "actor_id": user["id"]},
        )


@router.post("/ai/rewrite", operation_id="create_ai_request")
def create_ai_request(body: RewriteBody, user: dict = Depends(current_user)) -> AiRequestView:
    with db.write_tx() as conn:
        request_id = ai_service.create_request(
            conn, actor_id=user["id"], case_id=body.case_id, document_id=body.document_id,
            branch_id=body.branch_id, block_id=body.block_id, start=body.start,
            end=body.end, instruction=body.instruction,
            context_item_ids=body.context_item_ids, scenario=body.scenario,
        )
        ai_service.process_request(conn, request_id)
        view = ai_service.request_view(conn, user["id"], request_id)
        _publish(conn, request_id, user)
    return AiRequestView(**view)


@router.get("/cases/{case_id}/ai/requests", operation_id="list_ai_requests")
def list_ai_requests(case_id: str, user: dict = Depends(current_user)) -> AiRequestListResponse:
    with db.read() as conn:
        items = ai_service.list_requests(conn, user["id"], case_id)
    return AiRequestListResponse(items=items)


@router.get("/ai/requests/{request_id}", operation_id="get_ai_request")
def get_ai_request(request_id: str, user: dict = Depends(current_user)) -> AiRequestView:
    with db.read() as conn:
        return AiRequestView(**ai_service.request_view(conn, user["id"], request_id))


@router.post("/ai/requests/{request_id}/cancel", operation_id="cancel_ai_request")
def cancel_ai_request(request_id: str, user: dict = Depends(current_user)) -> AiRequestView:
    with db.write_tx() as conn:
        ai_service.cancel_request(conn, actor_id=user["id"], request_id=request_id)
        view = ai_service.request_view(conn, user["id"], request_id)
        _publish(conn, request_id, user)
    return AiRequestView(**view)


@router.post("/ai/requests/{request_id}/retry", operation_id="retry_ai_request")
def retry_ai_request(request_id: str, user: dict = Depends(current_user)) -> AiRequestView:
    with db.write_tx() as conn:
        ai_service.retry_request(conn, actor_id=user["id"], request_id=request_id)
        ai_service.process_request(conn, request_id)
        view = ai_service.request_view(conn, user["id"], request_id)
        _publish(conn, request_id, user)
    return AiRequestView(**view)


@router.post("/ai/requests/{request_id}/accept", operation_id="accept_ai_proposal")
def accept_ai_proposal(request_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        result = ai_service.accept_proposal(
            conn, actor_id=user["id"], request_id=request_id
        )
        _publish(conn, request_id, user)
    return result


@router.post("/ai/requests/{request_id}/reject", operation_id="reject_ai_proposal")
def reject_ai_proposal(request_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        result = ai_service.reject_proposal(
            conn, actor_id=user["id"], request_id=request_id
        )
        _publish(conn, request_id, user)
    return result


@router.post("/ai/requests/{request_id}/undo", operation_id="undo_ai_proposal")
def undo_ai_proposal(request_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        result = ai_service.undo_proposal(conn, actor_id=user["id"], request_id=request_id)
        _publish(conn, request_id, user)
    return result


@router.post("/ai/requests/{request_id}/feedback", operation_id="ai_feedback")
def ai_feedback(
    request_id: str, body: FeedbackBody, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        ai_service.add_feedback(
            conn, actor_id=user["id"], request_id=request_id, rating=body.rating,
            note=body.note,
        )
    return {"ok": True}


@router.get("/cases/{case_id}/context", operation_id="list_context")
def list_context(case_id: str, user: dict = Depends(current_user)) -> ContextListResponse:
    with db.read() as conn:
        items = ai_service.list_context(conn, user["id"], case_id)
    return ContextListResponse(items=items)


@router.post("/cases/{case_id}/context", operation_id="create_context")
def create_context(
    case_id: str, body: ContextBody, user: dict = Depends(current_user)
) -> ContextView:
    with db.write_tx() as conn:
        item = ai_service.create_context(
            conn, actor_id=user["id"], case_id=case_id, body=body.body,
            source_file_id=body.source_file_id, source_block_id=body.source_block_id,
        )
    return ContextView(**item)


@router.patch("/context/{context_id}", operation_id="update_context")
def update_context(
    context_id: str, body: ContextUpdateBody, user: dict = Depends(current_user)
) -> ContextView:
    with db.write_tx() as conn:
        item = ai_service.update_context(
            conn, actor_id=user["id"], context_id=context_id, body=body.body
        )
    return ContextView(**item)


@router.delete("/context/{context_id}", operation_id="delete_context")
def delete_context(context_id: str, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        ai_service.delete_context(conn, actor_id=user["id"], context_id=context_id)
    return {"ok": True}
