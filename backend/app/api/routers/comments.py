"""Comment routes: create, list, reply, resolve, reopen."""

from fastapi import APIRouter, Depends

from app.api.deps import current_user
from app.api.schemas.evidence import (
    CommentCreateBody,
    CommentListResponse,
    CommentReplyBody,
    CommentView,
)
from app.db import connection as db
from app.services import comments as comments_service

router = APIRouter(tags=["comments"])


@router.get(
    "/documents/{document_id}/branches/{branch_id}/comments",
    operation_id="list_comments",
)
def list_comments(
    document_id: str, branch_id: str, user: dict = Depends(current_user)
) -> CommentListResponse:
    with db.read() as conn:
        items = comments_service.list_comments(conn, user["id"], document_id, branch_id)
    return CommentListResponse(items=[CommentView(**item) for item in items])


@router.post(
    "/documents/{document_id}/branches/{branch_id}/comments",
    operation_id="create_comment",
)
def create_comment(
    document_id: str, branch_id: str, body: CommentCreateBody,
    user: dict = Depends(current_user),
) -> CommentView:
    with db.write_tx() as conn:
        item = comments_service.create_comment(
            conn, actor_id=user["id"], document_id=document_id, branch_id=branch_id,
            anchor_block_id=body.anchor_block_id, quote=body.quote, body=body.body,
            prefix=body.prefix, suffix=body.suffix,
        )
    return CommentView(**item)


@router.post("/comments/{comment_id}/resolve", operation_id="resolve_comment")
def resolve_comment(comment_id: str, user: dict = Depends(current_user)) -> CommentView:
    with db.write_tx() as conn:
        item = comments_service.set_comment_status(
            conn, actor_id=user["id"], comment_id=comment_id, status="resolved"
        )
    return CommentView(**item)


@router.post("/comments/{comment_id}/reopen", operation_id="reopen_comment")
def reopen_comment(comment_id: str, user: dict = Depends(current_user)) -> CommentView:
    with db.write_tx() as conn:
        item = comments_service.set_comment_status(
            conn, actor_id=user["id"], comment_id=comment_id, status="open"
        )
    return CommentView(**item)


@router.post("/comments/{comment_id}/replies", operation_id="reply_comment")
def reply_comment(
    comment_id: str, body: CommentReplyBody, user: dict = Depends(current_user)
) -> CommentView:
    with db.write_tx() as conn:
        item = comments_service.reply_comment(
            conn, actor_id=user["id"], parent_id=comment_id, body=body.body
        )
    return CommentView(**item)
