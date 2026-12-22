"""Version-checked, idempotent edits through one transaction (apply_edit)."""

import hashlib
import json
import unicodedata
import uuid
from datetime import UTC, datetime

from sqlalchemy import text

from app.core.errors import AppError, Conflict, Validation
from app.db import connection as db
from app.services import audit as audit_service
from app.services import reviews, revisions, text_merge
from app.services.docx_io import block_text

ALLOWED_TYPES = {"heading", "paragraph", "list_item"}


def _uid() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%fZ")


def _clean_content(content: list[dict]) -> list[dict]:
    spans = []
    for span in content:
        text = unicodedata.normalize("NFC", str(span.get("t", "")))
        if not text:
            continue
        marks = [m for m in (span.get("marks") or []) if m in ("bold", "italic")]
        item: dict = {"t": text}
        if marks:
            item["marks"] = marks
        spans.append(item)
    return spans


def _block_from_payload(block_id: str, payload: dict) -> dict:
    raw = payload.get("block") if isinstance(payload.get("block"), dict) else payload
    block_type = raw.get("type", "paragraph")
    if block_type not in ALLOWED_TYPES:
        raise Validation("That block type is not supported.")
    content = raw.get("content")
    if content is None:
        content = [{"t": str(raw.get("text", ""))}]
    if not isinstance(content, list):
        raise Validation("Block content must be a list of text spans.")
    block: dict = {"id": block_id, "type": block_type, "content": _clean_content(content)}
    if "level" in raw and block_type == "heading":
        block["level"] = max(1, min(4, int(raw.get("level") or 2)))
    if "list" in raw and block_type == "list_item":
        block["list"] = "bullet" if raw["list"] == "bullet" else "ordered"
        block["depth"] = int(raw.get("depth") or 0)
    return block


def _text_content(block: dict, text: str) -> None:
    block["content"] = _clean_content([{"t": text}])
    block.pop("marks", None)


def _find(blocks: list[dict], block_id: str) -> int | None:
    for index, block in enumerate(blocks):
        if block["id"] == block_id:
            return index
    return None


def _create_conflict(conn, *, branch_id, block_id, base_text, server_text, client_text,
                     user_id) -> str:
    conflict_id = _uid()
    conn.execute(
        text(
            "INSERT INTO conflicts (id, branch_id, block_id, base_text, server_text, "
            "client_text, client_user_id) VALUES (:i, :b, :blk, :base, :server, :client, :u)"
        ),
        {
            "i": conflict_id, "b": branch_id, "blk": block_id, "base": base_text,
            "server": server_text, "client": client_text, "u": user_id,
        },
    )
    return conflict_id


def _record_op(conn, *, branch_id, op_id, client_id, user_id, base_revision_id,
               result_revision_id, outcome, reject_reason, payload_hash) -> None:
    conn.execute(
        text(
            "INSERT INTO edit_ops (id, branch_id, op_id, client_id, user_id, "
            "base_revision_id, result_revision_id, outcome, reject_reason, payload_hash) "
            "VALUES (:i, :b, :o, :c, :u, :base, :res, :out, :rej, :h)"
        ),
        {
            "i": _uid(), "b": branch_id, "o": op_id, "c": client_id, "u": user_id,
            "base": base_revision_id, "res": result_revision_id, "out": outcome,
            "rej": reject_reason, "h": payload_hash,
        },
    )


def _apply_operation(blocks: list[dict], base_blocks: list[dict], op: dict,
                     user_id: str) -> tuple[list[dict], str, dict | None]:
    op_type = op.get("type")
    block_id = op.get("block_id")
    payload = op.get("payload") or {}
    head = [dict(block) for block in blocks]
    if op_type == "insert_block":
        if not block_id:
            raise Validation("An inserted block needs an id.")
        if _find(head, block_id) is not None:
            raise Validation("That block already exists.")
        new_block = _block_from_payload(block_id, payload)
        after = payload.get("after_block_id")
        position = len(head)
        if after:
            index = _find(head, after)
            if index is None:
                raise Validation("Choose an existing block to insert after.")
            position = index + 1
        head.insert(position, new_block)
        return head, "applied", None
    if not block_id:
        raise Validation("This change needs a block id.")
    index = _find(head, block_id)
    base_index = _find(base_blocks, block_id)
    base_block = base_blocks[base_index] if base_index is not None else None
    if op_type == "update_block":
        content = payload.get("content")
        if content is None:
            content = [{"t": str(payload.get("text", ""))}]
        client_block = _block_from_payload(block_id, {**payload, "content": content})
        if index is None:
            if base_block is None:
                new_block = client_block
                after = payload.get("after_block_id")
                position = len(head)
                if after and _find(head, after) is not None:
                    position = _find(head, after) + 1
                head.insert(position, new_block)
                return head, "applied", None
            conflict_text = block_text(client_block)
            return head, "conflict", {
                "block_id": block_id, "base_text": block_text(base_block),
                "server_text": None, "client_text": conflict_text, "user_id": user_id,
            }
        server_block = head[index]
        base_text = block_text(base_block) if base_block is not None else block_text(server_block)
        server_text = block_text(server_block)
        client_text = block_text(client_block)
        if server_text == base_text:
            merged_block = {**server_block, **client_block, "id": block_id}
            head[index] = merged_block
            return head, "applied", None
        result = text_merge.merge_block_text(base_text, server_text, client_text)
        if result["clean"]:
            _text_content(server_block, result["text"])
            return head, "merged", None
        return head, "conflict", {
            "block_id": block_id, "base_text": base_text, "server_text": server_text,
            "client_text": client_text, "user_id": user_id,
        }
    if op_type == "delete_block":
        if index is None:
            return head, "applied", None
        server_block = head[index]
        base_text = block_text(base_block) if base_block is not None else block_text(server_block)
        if block_text(server_block) != base_text:
            return head, "conflict", {
                "block_id": block_id, "base_text": base_text,
                "server_text": block_text(server_block), "client_text": None,
                "user_id": user_id,
            }
        head.pop(index)
        return head, "applied", None
    if op_type == "move_block":
        if index is None:
            raise Validation("That block no longer exists.")
        block = head.pop(index)
        after = payload.get("after_block_id")
        if after:
            target = _find(head, after)
            if target is None:
                raise Validation("Choose an existing block to move after.")
            head.insert(target + 1, block)
        else:
            head.insert(0, block)
        return head, "applied", None
    raise Validation("That edit type is not supported.")


def apply_edit(
    *, conn, user_id: str, document_id: str, branch_id: str, op: dict
) -> dict:
    try:
        context = revisions.branch_for_user(
            conn, user_id, document_id, branch_id, "doc.edit"
        )
    except AppError:
        raise
    document = context["document"]
    case_id = document["case_id"]
    op_id = str(op.get("op_id") or "").strip()
    if not op_id:
        raise Validation("Each change needs an op_id.")
    existing = conn.execute(
        text(
            "SELECT result_revision_id, outcome FROM edit_ops "
            "WHERE branch_id = :b AND op_id = :o"
        ),
        {"b": branch_id, "o": op_id},
    ).first()
    if existing is not None:
        return {
            "op_id": op_id, "revision_id": existing[0], "outcome": "duplicate",
            "conflict_id": None,
        }
    base_revision_id = op.get("base_revision_id") or context["branch"]["head_revision_id"]
    base_row = conn.execute(
        text("SELECT id FROM revisions WHERE id = :r AND document_id = :d"),
        {"r": base_revision_id, "d": document_id},
    ).first()
    if base_row is None:
        raise Conflict("This change was made against an unknown version.")
    head = context["branch"]["head_revision_id"]
    if head is None:
        raise Conflict("This branch has no saved version yet.")
    base_blocks = revisions.load_blocks(conn, base_revision_id)
    head_blocks = revisions.load_blocks(conn, head)
    new_blocks, outcome, conflict = _apply_operation(
        head_blocks, base_blocks, op, user_id
    )
    payload_hash = hashlib.sha256(
        json.dumps(op.get("payload") or {}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    client_id = op.get("client_id")
    if outcome == "conflict" and conflict is not None:
        conflict_id = _create_conflict(conn, branch_id=branch_id, **conflict)
        _record_op(
            conn, branch_id=branch_id, op_id=op_id, client_id=client_id, user_id=user_id,
            base_revision_id=base_revision_id, result_revision_id=None,
            outcome="conflict", reject_reason=None, payload_hash=payload_hash,
        )
        audit_service.record(
            conn, actor_id=user_id, case_id=case_id, action="edit.conflict",
            object_type="conflict", object_id=conflict_id,
        )
        return {"op_id": op_id, "revision_id": None, "outcome": "conflict",
                "conflict_id": conflict_id}
    kind = op.get("kind") if op.get("kind") in ("autosave", "manual", "ai") else "autosave"
    revision_id = revisions.create_revision(
        conn,
        document_id=document_id,
        branch_id=branch_id,
        blocks=new_blocks,
        kind=kind,
        author_id=user_id,
        parents=[head],
    )
    revisions.cas_head(conn, branch_id, head, revision_id)
    _record_op(
        conn, branch_id=branch_id, op_id=op_id, client_id=client_id, user_id=user_id,
        base_revision_id=base_revision_id, result_revision_id=revision_id,
        outcome=outcome, reject_reason=None, payload_hash=payload_hash,
    )
    from app.services import comments

    comments.reanchor_comments(
        conn, document_id=document_id, branch_id=branch_id, blocks=new_blocks
    )
    audit_service.record(
        conn, actor_id=user_id, case_id=case_id, action="doc.edit",
        object_type="revision", object_id=revision_id, revision_id=revision_id,
        meta={"outcome": outcome, "payload_hash": payload_hash},
    )
    reviews.on_branch_changed(conn, branch_id=branch_id, actor_id=user_id)
    return {"op_id": op_id, "revision_id": revision_id, "outcome": outcome,
            "conflict_id": None}


def record_rejected_access(*, user_id: str, document_id: str) -> None:
    """Audit a refused edit in its own transaction (the edit transaction rolled back)."""
    with db.write_tx() as conn:
        row = conn.execute(
            text("SELECT case_id FROM documents WHERE id = :d"), {"d": document_id}
        ).first()
        audit_service.record(
            conn, actor_id=user_id, case_id=row[0] if row else None,
            action="edit_rejected_no_access", object_type="document",
            object_id=document_id,
        )


def list_conflicts(conn, user_id: str, document_id: str, branch_id: str, status: str = "open"):
    revisions.branch_for_user(conn, user_id, document_id, branch_id, "doc.read")
    rows = conn.execute(
        text(
            "SELECT c.*, u.name AS client_name FROM conflicts c "
            "LEFT JOIN users u ON u.id = c.client_user_id "
            "WHERE c.branch_id = :b AND (:s IS NULL OR c.status = :s) "
            "ORDER BY c.created_at"
        ),
        {"b": branch_id, "s": status or None},
    ).fetchall()
    return [dict(row._mapping) for row in rows]


def resolve_conflict(
    conn, *, actor_id: str, conflict_id: str, choice: str, custom_text: str | None,
    reason: str,
) -> str:
    conflict_row = conn.execute(
        text("SELECT * FROM conflicts WHERE id = :i"), {"i": conflict_id}
    ).first()
    if conflict_row is None:
        from app.core.errors import NotFound

        raise NotFound()
    conflict = dict(conflict_row._mapping)
    branch_row = conn.execute(
        text("SELECT * FROM branches WHERE id = :b"), {"b": conflict["branch_id"]}
    ).first()
    if branch_row is None:
        from app.core.errors import NotFound

        raise NotFound()
    branch = dict(branch_row._mapping)
    document = revisions.document_for_user(
        conn, actor_id, branch["document_id"], "doc.edit"
    )
    if conflict["status"] == "resolved" and conflict["resolved_revision_id"]:
        return conflict["resolved_revision_id"]
    if not (reason or "").strip():
        raise Validation("Give a short reason for this decision.")
    if choice == "mine":
        chosen = conflict["client_text"]
    elif choice == "theirs":
        chosen = conflict["server_text"]
    elif choice == "custom":
        if not (custom_text or "").strip():
            raise Validation("Type the combined wording you want.")
        chosen = custom_text
    else:
        raise Validation("Choose one of the three resolutions.")
    head = branch["head_revision_id"]
    if head is None:
        raise Conflict("This branch has no saved version yet.")
    blocks = revisions.load_blocks(conn, head)
    index = _find(blocks, conflict["block_id"])
    if chosen is None:
        if index is not None:
            blocks.pop(index)
    else:
        if index is None:
            blocks.append(
                {"id": conflict["block_id"], "type": "paragraph",
                 "content": [{"t": unicodedata.normalize("NFC", chosen)}]}
            )
        else:
            _text_content(blocks[index], unicodedata.normalize("NFC", chosen))
    revision_id = revisions.create_revision(
        conn,
        document_id=branch["document_id"],
        branch_id=branch["id"],
        blocks=blocks,
        kind="manual",
        author_id=actor_id,
        note="Conflict resolved",
        parents=[head],
    )
    revisions.cas_head(conn, branch["id"], head, revision_id)
    conn.execute(
        text(
            "UPDATE conflicts SET status = 'resolved', resolved_by = :u, "
            "resolution_text = :t, reason = :r, resolved_revision_id = :rev, "
            "resolved_at = :now WHERE id = :i"
        ),
        {
            "u": actor_id, "t": chosen, "r": reason.strip()[:500],
            "rev": revision_id, "now": _now(), "i": conflict_id,
        },
    )
    from app.services import comments

    comments.reanchor_comments(
        conn, document_id=branch["document_id"], branch_id=branch["id"], blocks=blocks
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=document["case_id"], action="conflict.resolve",
        object_type="conflict", object_id=conflict_id, revision_id=revision_id,
        meta={"choice": choice},
    )
    reviews.on_branch_changed(conn, branch_id=branch["id"], actor_id=actor_id)
    return revision_id
