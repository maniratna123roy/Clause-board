"""Immutable revisions, snapshots, restore, diff and the merge base (LCA)."""

import difflib
import hashlib
import json
import uuid

from sqlalchemy import text

from app.core.errors import Conflict, NotFound, Validation
from app.security.authorize import authorize
from app.services import audit as audit_service


def _uid() -> str:
    return uuid.uuid4().hex


def snapshot_json(blocks: list[dict]) -> str:
    return json.dumps({"blocks": blocks}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def content_hash(blocks: list[dict]) -> str:
    return hashlib.sha256(snapshot_json(blocks).encode("utf-8")).hexdigest()


def head_revision(conn, branch_id: str) -> str | None:
    row = conn.execute(
        text("SELECT head_revision_id FROM branches WHERE id = :b"), {"b": branch_id}
    ).first()
    return None if row is None else row[0]


def revision_row(conn, revision_id: str) -> dict | None:
    row = conn.execute(
        text(
            "SELECT r.*, u.name AS author_name FROM revisions r "
            "LEFT JOIN users u ON u.id = r.author_id WHERE r.id = :r"
        ),
        {"r": revision_id},
    ).first()
    return None if row is None else dict(row._mapping)


def load_blocks(conn, revision_id: str) -> list[dict]:
    row = conn.execute(
        text("SELECT snapshot_json FROM revisions WHERE id = :r"), {"r": revision_id}
    ).first()
    if row is None:
        raise NotFound()
    return json.loads(row[0]).get("blocks", [])


def parents_of(conn, revision_id: str) -> list[str]:
    rows = conn.execute(
        text(
            "SELECT parent_id FROM revision_parents WHERE revision_id = :r ORDER BY ordinal"
        ),
        {"r": revision_id},
    ).fetchall()
    return [row[0] for row in rows]


def create_revision(
    conn,
    *,
    document_id: str,
    branch_id: str,
    blocks: list[dict],
    kind: str,
    author_id: str | None,
    note: str | None = None,
    parents: list[str] | tuple[str, ...] = (),
    revision_id: str | None = None,
) -> str:
    rid = revision_id or _uid()
    payload = snapshot_json(blocks)
    conn.execute(
        text(
            "INSERT INTO revisions (id, document_id, branch_id, kind, author_id, note, "
            "snapshot_json, content_hash) VALUES (:i, :d, :b, :k, :a, :n, :s, :h)"
        ),
        {
            "i": rid, "d": document_id, "b": branch_id, "k": kind, "a": author_id,
            "n": note, "s": payload, "h": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        },
    )
    for ordinal, parent in enumerate(parents[:2]):
        conn.execute(
            text(
                "INSERT INTO revision_parents (revision_id, parent_id, ordinal) "
                "VALUES (:r, :p, :o)"
            ),
            {"r": rid, "p": parent, "o": ordinal},
        )
    return rid


def cas_head(conn, branch_id: str, old_head: str | None, new_head: str) -> None:
    result = conn.execute(
        text(
            "UPDATE branches SET head_revision_id = :n WHERE id = :b "
            "AND head_revision_id IS :old"
        ),
        {"n": new_head, "b": branch_id, "old": old_head},
    )
    if result.rowcount != 1:
        raise Conflict("The branch changed while you were working. Refresh and try again.")


def document_for_user(conn, user_id: str, document_id: str, action: str) -> dict:
    row = conn.execute(
        text("SELECT * FROM documents WHERE id = :d"), {"d": document_id}
    ).first()
    if row is None:
        raise NotFound()
    document = dict(row._mapping)
    authorize(conn, user_id, document["case_id"], action)
    return document


def branch_for_user(conn, user_id: str, document_id: str, branch_id: str, action: str) -> dict:
    document = document_for_user(conn, user_id, document_id, action)
    branch = conn.execute(
        text(
            "SELECT * FROM branches WHERE id = :b AND document_id = :d"
        ),
        {"b": branch_id, "d": document_id},
    ).first()
    if branch is None:
        raise NotFound()
    return {"document": document, "branch": dict(branch._mapping)}


def restore_revision(conn, *, actor_id: str, revision_id: str) -> str:
    target = revision_row(conn, revision_id)
    if target is None:
        raise NotFound()
    authorize(conn, actor_id, _case_of_document(conn, target["document_id"]), "doc.edit")
    branch_id = target["branch_id"]
    head = head_revision(conn, branch_id)
    if head is None:
        raise Conflict("This branch has no saved version to restore onto.")
    blocks = load_blocks(conn, revision_id)
    new_id = create_revision(
        conn,
        document_id=target["document_id"],
        branch_id=branch_id,
        blocks=blocks,
        kind="restore",
        author_id=actor_id,
        note=f"Restored from r {revision_id[:8]}",
        parents=[head],
    )
    cas_head(conn, branch_id, head, new_id)
    from app.services import comments

    comments.reanchor_comments(
        conn, document_id=target["document_id"], branch_id=branch_id, blocks=blocks
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=_case_of_document(conn, target["document_id"]),
        action="revision.restore", object_type="revision", object_id=new_id,
        revision_id=new_id, meta={"restored_from": revision_id[:8]},
    )
    _notify_branch_changed(conn, branch_id, actor_id)
    return new_id


def _case_of_document(conn, document_id: str) -> str:
    row = conn.execute(
        text("SELECT case_id FROM documents WHERE id = :d"), {"d": document_id}
    ).first()
    if row is None:
        raise NotFound()
    return row[0]


def _notify_branch_changed(conn, branch_id: str, actor_id: str | None) -> None:
    from app.services import reviews

    reviews.on_branch_changed(conn, branch_id=branch_id, actor_id=actor_id)


def _ancestor_map(conn, start: str) -> dict[str, set[str]]:
    cache: dict[str, set[str]] = {}

    def walk(node: str) -> set[str]:
        if node in cache:
            return cache[node]
        agg: set[str] = {node}
        cache[node] = agg
        for parent in parents_of(conn, node):
            agg |= walk(parent)
        cache[node] = agg
        return agg

    walk(start)
    return cache


def merge_base(conn, rev_a: str, rev_b: str) -> str:
    if rev_a == rev_b:
        return rev_a
    map_a = _ancestor_map(conn, rev_a)
    map_b = _ancestor_map(conn, rev_b)
    common = map_a[rev_a] & map_b[rev_b]
    if not common:
        raise Validation("These branches have no shared starting version.")
    best = set()
    for candidate in common:
        ancestor_of_other = any(
            candidate in map_a[other] - {other}
            for other in common
            if other != candidate
        )
        if not ancestor_of_other:
            best.add(candidate)
    if len(best) != 1:
        raise Validation("These branches have more than one shared starting version.")
    return best.pop()


def _word_segments(old: str, new: str) -> list[dict]:
    a = re_ws(old)
    b = re_ws(new)
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    segments: list[dict] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            segments.append({"t": "".join(a[i1:i2]), "mark": "eq"})
        else:
            if i2 > i1:
                segments.append({"t": "".join(a[i1:i2]), "mark": "del"})
            if j2 > j1:
                segments.append({"t": "".join(b[j1:j2]), "mark": "ins"})
    return segments


def re_ws(text: str) -> list[str]:
    import re

    return re.findall(r"\S+|\s+", text or "")


def diff_revisions(conn, user_id: str, from_id: str, to_id: str) -> dict:
    from app.services.docx_io import block_text

    first = revision_row(conn, from_id)
    second = revision_row(conn, to_id)
    if first is None or second is None:
        raise NotFound()
    authorize(conn, user_id, _case_of_document(conn, first["document_id"]), "doc.read")
    authorize(conn, user_id, _case_of_document(conn, second["document_id"]), "doc.read")
    old_blocks = load_blocks(conn, from_id)
    new_blocks = load_blocks(conn, to_id)
    old_map = {b["id"]: b for b in old_blocks}
    new_map = {b["id"]: b for b in new_blocks}
    old_order = [b["id"] for b in old_blocks]
    new_order = [b["id"] for b in new_blocks]
    result: list[dict] = []
    seen: set[str] = set()
    ordered = list(new_order) + [bid for bid in old_order if bid not in new_map]
    for block_id in ordered:
        if block_id in seen:
            continue
        seen.add(block_id)
        old_block = old_map.get(block_id)
        new_block = new_map.get(block_id)
        if old_block is None:
            result.append(
                {"block_id": block_id, "change": "added", "old_text": "",
                 "new_text": block_text(new_block), "segments": []}
            )
        elif new_block is None:
            result.append(
                {"block_id": block_id, "change": "removed",
                 "old_text": block_text(old_block), "new_text": "", "segments": []}
            )
        else:
            old_text = block_text(old_block)
            new_text = block_text(new_block)
            if old_text == new_text:
                moved = old_order.index(block_id) != new_order.index(block_id)
                result.append(
                    {"block_id": block_id, "change": "moved" if moved else "same",
                     "old_text": old_text, "new_text": new_text, "segments": []}
                )
            else:
                result.append(
                    {"block_id": block_id, "change": "changed", "old_text": old_text,
                     "new_text": new_text, "segments": _word_segments(old_text, new_text)}
                )
    return {"from_revision_id": from_id, "to_revision_id": to_id, "blocks": result}
