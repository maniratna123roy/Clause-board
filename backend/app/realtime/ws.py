"""WebSocket endpoint: cookie session, Origin allow-list, authorize on every message."""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.errors import AppError
from app.db import connection as db
from app.realtime.hub import hub
from app.security.sessions import COOKIE_NAME, user_for_token
from app.services import edits as edits_service
from app.services import revisions

router = APIRouter()

OP_TYPES = {"update_block", "insert_block", "delete_block", "move_block"}


def _authorize_socket(ws: WebSocket) -> dict | None:
    settings = get_settings()
    origin = ws.headers.get("origin")
    if origin is not None and origin not in settings.origins:
        return None
    token = ws.cookies.get(COOKIE_NAME)
    if not token:
        return None
    with db.read() as conn:
        user = user_for_token(conn, token)
        if user is None:
            return None
        return user


def _room_state(user_id: str, document_id: str, branch_id: str) -> dict:
    with db.read() as conn:
        context = revisions.branch_for_user(
            conn, user_id, document_id, branch_id, "doc.read"
        )
        head = context["branch"]["head_revision_id"]
        blocks = revisions.load_blocks(conn, head) if head else []
        open_conflicts = (
            edits_service.list_conflicts(conn, user_id, document_id, branch_id, "open")
            if head else []
        )
        return {
            "head_revision_id": head,
            "snapshot": {"blocks": blocks},
            "open_conflicts": open_conflicts,
            "case_id": context["document"]["case_id"],
        }


@router.websocket("/ws/documents/{document_id}/branches/{branch_id}")
async def document_socket(ws: WebSocket, document_id: str, branch_id: str) -> None:
    user = _authorize_socket(ws)
    if user is None:
        await ws.close(code=4403)
        return
    try:
        state = await run_in_threadpool(_room_state, user["id"], document_id, branch_id)
    except AppError:
        await ws.close(code=4403)
        return
    await ws.accept()
    joined = False
    key = (document_id, branch_id)
    try:
        while True:
            try:
                message = await ws.receive_json()
            except WebSocketDisconnect:
                break
            except ValueError:
                continue
            msg_type = message.get("type")
            if msg_type == "hello":
                try:
                    state = await run_in_threadpool(
                        _room_state, user["id"], document_id, branch_id
                    )
                except AppError:
                    await ws.send_json({"type": "access_revoked"})
                    await ws.close(code=4403)
                    break
                await hub.join(ws, document_id, branch_id, user, state["case_id"])
                joined = True
                await ws.send_json(
                    {
                        "type": "welcome",
                        "head_revision_id": state["head_revision_id"],
                        "snapshot": state["snapshot"],
                        "presence": hub.presence(*key),
                        "open_conflicts": state["open_conflicts"],
                    }
                )
                await hub.broadcast(
                    document_id, branch_id,
                    {"type": "presence", "presence": hub.presence(*key)},
                )
            elif msg_type == "op" or msg_type in OP_TYPES:
                if not joined:
                    continue
                op_id = message.get("op_id")
                op_copy = dict(message)
                if msg_type in OP_TYPES:
                    op_copy["type"] = msg_type
                elif not op_copy.get("type") or op_copy.get("type") == "op":
                    op_copy["type"] = message.get("op_type", "")

                def _apply(op_payload=op_copy):
                    with db.write_tx() as conn:
                        return edits_service.apply_edit(
                            conn=conn, user_id=user["id"], document_id=document_id,
                            branch_id=branch_id, op=op_payload,
                        )

                try:
                    result = await run_in_threadpool(_apply)
                except AppError as exc:
                    if exc.status_code == 404:
                        await run_in_threadpool(
                            edits_service.record_rejected_access,
                            user_id=user["id"], document_id=document_id,
                        )
                        await ws.send_json(
                            {"type": "reject", "op_id": op_id, "reason": "ACCESS_REVOKED"}
                        )
                        await ws.close(code=4403)
                        break
                    await ws.send_json(
                        {"type": "reject", "op_id": op_id, "reason": "INVALID"}
                    )
                    continue
                if result["outcome"] == "conflict":
                    await ws.send_json(
                        {
                            "type": "conflict",
                            "op_id": op_id,
                            "conflict_id": result["conflict_id"],
                            "block_id": message.get("block_id"),
                        }
                    )
                else:
                    await ws.send_json(
                        {
                            "type": "ack",
                            "op_id": op_id,
                            "revision_id": result["revision_id"],
                            "outcome": result["outcome"],
                        }
                    )
                    if result["outcome"] in ("applied", "merged", "duplicate"):
                        await hub.broadcast(
                            document_id, branch_id,
                            {
                                "type": "remote_op",
                                "revision_id": result["revision_id"],
                                "author": user["name"],
                                "author_id": user["id"],
                                "op_id": op_id,
                                "op_type": op_copy.get("type"),
                                "block_id": message.get("block_id"),
                            },
                            exclude=ws,
                        )
            elif msg_type == "presence":
                if joined:
                    hub.update_presence(
                        ws, document_id, branch_id,
                        {
                            "block_id": message.get("cursor_block_id"),
                            "state": message.get("state", "online"),
                        },
                    )
                    await hub.broadcast(
                        document_id, branch_id,
                        {"type": "presence", "presence": hub.presence(*key)},
                    )
            elif msg_type == "ping":
                await ws.send_json({"type": "pong"})
    finally:
        await hub.leave(ws, document_id, branch_id)
        if joined:
            await hub.broadcast(
                document_id, branch_id, {"type": "presence", "presence": hub.presence(*key)}
            )
