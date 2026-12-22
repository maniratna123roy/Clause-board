"""Anchored comments: block id + quote + prefix/suffix; survive edits and moves."""

import uuid

from sqlalchemy import text

from app.core.errors import NotFound, Validation
from app.security.authorize import authorize
from app.services import audit as audit_service
from app.services import revisions
from app.services.docx_io import block_text


def _uid() -> str:
    return uuid.uuid4().hex


def _comment_view(row) -> dict:
    data = dict(row._mapping)
    return {
        "id": data["id"], "case_id": data["case_id"], "document_id": data["document_id"],
        "branch_id": data["branch_id"], "anchor_block_id": data["anchor_block_id"],
        "anchor_start": data["anchor_start"], "anchor_end": data["anchor_end"],
        "anchor_quote": data["anchor_quote"], "anchor_prefix": data["anchor_prefix"],
        "anchor_suffix": data["anchor_suffix"],
        "created_revision_id": data["created_revision_id"],
        "location_status": data["location_status"], "author_id": data["author_id"],
        "author_name": data.get("author_name"), "body": data["body"],
        "status": data["status"], "parent_id": data["parent_id"],
        "created_at": data["created_at"],
    }


def _find_quote(text_value: str, quote: str) -> tuple[int | None, int | None]:
    if not quote:
        return None, None
    index = text_value.find(quote)
    if index < 0:
        return None, None
    return index, index + len(quote)


def _anchor(block_text_value: str, quote: str, prefix: str | None,
            suffix: str | None) -> tuple[int, int, str, str]:
    start, end = _find_quote(block_text_value, quote)
    if start is None or end is None:
        raise Validation("The quoted text wasn't found in this paragraph.")
    clean_prefix = prefix if prefix is not None else block_text_value[max(0, start - 20):start]
    clean_suffix = suffix if suffix is not None else block_text_value[end:end + 20]
    return start, end, clean_prefix, clean_suffix


def _case_of_document(conn, document_id: str) -> str:
    row = conn.execute(
        text("SELECT case_id FROM documents WHERE id = :d"), {"d": document_id}
    ).first()
    if row is None:
        raise NotFound()
    return row[0]


def create_comment(
    conn, *, actor_id: str, document_id: str, branch_id: str, anchor_block_id: str,
    quote: str, body: str, prefix: str | None = None, suffix: str | None = None
) -> dict:
    case_id = _case_of_document(conn, document_id)
    authorize(conn, actor_id, case_id, "comment.create")
    context = revisions.branch_for_user(conn, actor_id, document_id, branch_id, "case.view")
    if not (body or "").strip():
        raise Validation("Write a comment first.")
    head = context["branch"]["head_revision_id"]
    blocks = revisions.load_blocks(conn, head)
    block = next((b for b in blocks if b["id"] == anchor_block_id), None)
    if block is None:
        raise Validation("That paragraph is no longer in this version.")
    start, end, clean_prefix, clean_suffix = _anchor(block_text(block), quote, prefix, suffix)
    comment_id = _uid()
    conn.execute(
        text(
            "INSERT INTO comments (id, case_id, document_id, branch_id, anchor_block_id, "
            "anchor_start, anchor_end, anchor_quote, anchor_prefix, anchor_suffix, "
            "created_revision_id, location_status, author_id, body) "
            "VALUES (:i, :c, :d, :b, :blk, :s, :e, :q, :pre, :suf, :rev, 'ok', :a, :body)"
        ),
        {
            "i": comment_id, "c": case_id, "d": document_id, "b": branch_id,
            "blk": anchor_block_id, "s": start, "e": end, "q": quote,
            "pre": clean_prefix, "suf": clean_suffix, "rev": head, "a": actor_id,
            "body": body.strip()[:4000],
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="comment.create",
        object_type="comment", object_id=comment_id, revision_id=head,
    )
    return get_comment(conn, actor_id, comment_id)


def get_comment(conn, user_id: str, comment_id: str) -> dict:
    row = conn.execute(
        text(
            "SELECT c.*, u.name AS author_name FROM comments c "
            "LEFT JOIN users u ON u.id = c.author_id WHERE c.id = :i"
        ),
        {"i": comment_id},
    ).first()
    if row is None:
        raise NotFound()
    authorize(conn, user_id, row.case_id, "case.view")
    return _comment_view(row)


def list_comments(conn, user_id: str, document_id: str, branch_id: str) -> list[dict]:
    case_id = _case_of_document(conn, document_id)
    authorize(conn, user_id, case_id, "case.view")
    branch = conn.execute(
        text("SELECT id FROM branches WHERE id = :b AND document_id = :d"),
        {"b": branch_id, "d": document_id},
    ).first()
    if branch is None:
        raise NotFound()
    rows = conn.execute(
        text(
            "SELECT c.*, u.name AS author_name FROM comments c "
            "LEFT JOIN users u ON u.id = c.author_id "
            "WHERE c.document_id = :d AND c.branch_id = :b "
            "ORDER BY c.created_at, c.id"
        ),
        {"d": document_id, "b": branch_id},
    ).fetchall()
    return [_comment_view(row) for row in rows]


def reply_comment(conn, *, actor_id: str, parent_id: str, body: str) -> dict:
    parent = conn.execute(
        text("SELECT * FROM comments WHERE id = :i"), {"i": parent_id}
    ).first()
    if parent is None:
        raise NotFound()
    authorize(conn, actor_id, parent.case_id, "comment.create")
    if not (body or "").strip():
        raise Validation("Write a reply first.")
    reply_id = _uid()
    conn.execute(
        text(
            "INSERT INTO comments (id, case_id, document_id, branch_id, anchor_block_id, "
            "anchor_start, anchor_end, anchor_quote, anchor_prefix, anchor_suffix, "
            "created_revision_id, location_status, author_id, body, parent_id) "
            "VALUES (:i, :c, :d, :b, :blk, :s, :e, :q, :pre, :suf, :rev, :loc, :a, :body, :p)"
        ),
        {
            "i": reply_id, "c": parent.case_id, "d": parent.document_id,
            "b": parent.branch_id, "blk": parent.anchor_block_id,
            "s": parent.anchor_start, "e": parent.anchor_end, "q": parent.anchor_quote,
            "pre": parent.anchor_prefix, "suf": parent.anchor_suffix,
            "rev": parent.created_revision_id, "loc": parent.location_status,
            "a": actor_id, "body": body.strip()[:4000], "p": parent_id,
        },
    )
    return get_comment(conn, actor_id, reply_id)


def set_comment_status(conn, *, actor_id: str, comment_id: str, status: str) -> dict:
    row = conn.execute(
        text("SELECT * FROM comments WHERE id = :i"), {"i": comment_id}
    ).first()
    if row is None:
        raise NotFound()
    action = "comment.resolve" if status == "resolved" else "comment.create"
    authorize(conn, actor_id, row.case_id, action)
    conn.execute(
        text("UPDATE comments SET status = :s WHERE id = :i"),
        {"s": status, "i": comment_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=row.case_id,
        action=f"comment.{status}", object_type="comment", object_id=comment_id,
    )
    return get_comment(conn, actor_id, comment_id)


def reanchor_comments(conn, *, document_id: str, branch_id: str, blocks: list[dict],
                      actor_id: str | None = None) -> None:
    rows = conn.execute(
        text(
            "SELECT * FROM comments WHERE document_id = :d AND branch_id = :b "
            "AND parent_id IS NULL"
        ),
        {"d": document_id, "b": branch_id},
    ).fetchall()
    if not rows:
        return
    block_index = {block["id"]: index for index, block in enumerate(blocks)}
    block_map = {block["id"]: block for block in blocks}
    created_index_cache: dict[str, dict[str, int]] = {}
    for row in rows:
        comment = dict(row._mapping)
        anchor_id = comment["anchor_block_id"]
        current_index = block_index.get(anchor_id)
        block = block_map.get(anchor_id)
        if block is None:
            new_status = "unresolved"
            start = comment["anchor_start"]
            end = comment["anchor_end"]
        else:
            value = block_text(block)
            start, end = _find_quote(value, comment["anchor_quote"])
            if start is None or end is None:
                new_status = "text_changed"
            else:
                created_rev = comment["created_revision_id"]
                old_index = None
                if created_rev:
                    if created_rev not in created_index_cache:
                        old_blocks = revisions.load_blocks(conn, created_rev)
                        created_index_cache[created_rev] = {
                            b["id"]: i for i, b in enumerate(old_blocks)
                        }
                    old_index = created_index_cache[created_rev].get(anchor_id)
                moved = old_index is not None and current_index != old_index
                new_status = "moved" if moved else "ok"
        conn.execute(
            text(
                "UPDATE comments SET anchor_start = :s, anchor_end = :e, "
                "location_status = :loc WHERE id = :i"
            ),
            {"s": start, "e": end, "loc": new_status, "i": comment["id"]},
        )
        conn.execute(
            text(
                "UPDATE comments SET location_status = :loc "
                "WHERE parent_id = :p"
            ),
            {"loc": new_status, "p": comment["id"]},
        )
