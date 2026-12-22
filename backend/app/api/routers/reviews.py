"""Review and merge routes: request, preview, resolutions, approve, merge."""

from fastapi import APIRouter, Depends, Header

from app.api.deps import current_user
from app.api.schemas.reviews import (
    ApproveBody,
    CreateReviewBody,
    MergeResponse,
    PreviewView,
    ResolveBody,
    ReviewCommentBody,
    ReviewDetail,
    ReviewListResponse,
)
from app.db import connection as db
from app.realtime.hub import hub
from app.services import merge as merge_service
from app.services import reviews as reviews_service

router = APIRouter(tags=["reviews"])


@router.post("/reviews", operation_id="request_review")
def request_review(body: CreateReviewBody, user: dict = Depends(current_user)) -> dict:
    with db.write_tx() as conn:
        review_id = reviews_service.request_review(
            conn, actor_id=user["id"], document_id=body.document_id,
            source_branch_id=body.source_branch_id,
            target_branch_id=body.target_branch_id, due_at=body.due_at,
        )
    return {"id": review_id}


@router.get("/cases/{case_id}/reviews", operation_id="list_reviews")
def list_reviews(case_id: str, user: dict = Depends(current_user)) -> ReviewListResponse:
    with db.read() as conn:
        items = reviews_service.list_reviews(conn, user["id"], case_id)
    return ReviewListResponse(items=items)


@router.get("/reviews/{review_id}", operation_id="get_review")
def get_review(review_id: str, user: dict = Depends(current_user)) -> ReviewDetail:
    with db.read() as conn:
        return ReviewDetail(**reviews_service.get_review(conn, user["id"], review_id))


@router.post("/reviews/{review_id}/preview", operation_id="build_preview")
def build_preview(
    review_id: str, user: dict = Depends(current_user), preview: bool = True
) -> PreviewView:
    _ = preview
    with db.write_tx() as conn:
        result = reviews_service.build_preview(conn, user["id"], review_id)
    return PreviewView(
        id=result["id"], preview_no=result["preview_no"], base_rev_id=result["base_rev_id"],
        source_rev_id=result["source_rev_id"], target_rev_id=result["target_rev_id"],
        result_hash=result["result_hash"], blocks=result["result_blocks"],
        conflicts=result["conflicts"], resolutions=result["resolutions"],
        status=result["status"],
    )


@router.post("/reviews/{review_id}/resolutions", operation_id="save_resolutions")
def save_resolutions(
    review_id: str, body: ResolveBody, user: dict = Depends(current_user)
) -> PreviewView:
    with db.write_tx() as conn:
        result = reviews_service.save_resolutions(
            conn, actor_id=user["id"], review_id=review_id, preview_id=body.preview_id,
            resolutions=[item.model_dump() for item in body.resolutions],
        )
    return PreviewView(
        id=result["id"], preview_no=result["preview_no"], base_rev_id=result["base_rev_id"],
        source_rev_id=result["source_rev_id"], target_rev_id=result["target_rev_id"],
        result_hash=result["result_hash"], blocks=result["result_blocks"],
        conflicts=result["conflicts"], resolutions=result["resolutions"],
        status=result["status"],
    )


@router.post("/reviews/{review_id}/comment", operation_id="comment_on_review")
def comment_on_review(
    review_id: str, body: ReviewCommentBody, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        reviews_service.add_review_comment(
            conn, actor_id=user["id"], review_id=review_id, body=body.body
        )
    return {"ok": True}


@router.post("/reviews/{review_id}/request-changes", operation_id="request_changes")
def request_changes(
    review_id: str, body: ReviewCommentBody, user: dict = Depends(current_user)
) -> dict:
    with db.write_tx() as conn:
        reviews_service.request_changes(
            conn, actor_id=user["id"], review_id=review_id, body=body.body
        )
    return {"ok": True}


@router.post("/reviews/{review_id}/approve", operation_id="approve_review")
def approve_review(
    review_id: str, body: ApproveBody, user: dict = Depends(current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> dict:
    with db.write_tx() as conn:
        stored = reviews_service.idempotency_lookup(
            conn, idempotency_key, user["id"], f"approve:{review_id}"
        )
        if stored is not None:
            return stored
        result = reviews_service.approve_review(
            conn, actor_id=user["id"], review_id=review_id, preview_id=body.preview_id
        )
        reviews_service.idempotency_store(
            conn, idempotency_key, user["id"], f"approve:{review_id}", result
        )
    return result


@router.post("/reviews/{review_id}/merge", operation_id="merge_review")
def merge_review(
    review_id: str, user: dict = Depends(current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> MergeResponse:
    with db.write_tx() as conn:
        stored = reviews_service.idempotency_lookup(
            conn, idempotency_key, user["id"], f"merge:{review_id}"
        )
        if stored is not None:
            return MergeResponse(**stored)
        result = merge_service.execute_merge(
            conn, actor_id=user["id"], review_id=review_id
        )
        reviews_service.idempotency_store(
            conn, idempotency_key, user["id"], f"merge:{review_id}", result
        )
        review = conn.execute(
            __import__("sqlalchemy").text(
                "SELECT document_id, target_branch_id FROM review_requests WHERE id = :r"
            ),
            {"r": review_id},
        ).first()
    if review is not None:
        hub.publish(
            review[0], review[1],
            {"type": "remote_op", "revision_id": result["revision_id"],
             "author": user["name"], "author_id": user["id"], "op_type": "merge"},
        )
    return MergeResponse(**result)
