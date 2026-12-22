"""Review state machine: requests, immutable previews, resolutions, bound approvals."""

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import text

from app.core.errors import Conflict, NotFound, Validation
from app.security.authorize import authorize
from app.services import audit as audit_service
from app.services import revisions, text_merge


def _uid() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%fZ")


# ---------- idempotency helpers (shared with merge) ----------

def idempotency_lookup(conn, key: str | None, user_id: str, route: str) -> dict | None:
    if not key:
        return None
    row = conn.execute(
        text(
            "SELECT response_json FROM idempotency_keys "
            "WHERE key = :k AND user_id = :u AND route = :r"
        ),
        {"k": key, "u": user_id, "r": route},
    ).first()
    return None if row is None else json.loads(row[0])


def idempotency_store(conn, key: str | None, user_id: str, route: str, response: dict) -> None:
    if not key:
        return
    conn.execute(
        text(
            "INSERT OR IGNORE INTO idempotency_keys (key, user_id, route, response_json) "
            "VALUES (:k, :u, :r, :j)"
        ),
        {"k": key, "u": user_id, "r": route, "j": json.dumps(response, sort_keys=True)},
    )


# ---------- review reads / writes ----------

def _review_row(conn, review_id: str) -> dict:
    row = conn.execute(
        text(
            "SELECT rr.*, d.title AS document_title, d.case_id AS doc_case_id, "
            "sb.name AS source_branch_name, tb.name AS target_branch_name, "
            "u.name AS requested_by_name, sb.head_revision_id AS source_head, "
            "tb.head_revision_id AS target_head "
            "FROM review_requests rr JOIN documents d ON d.id = rr.document_id "
            "JOIN branches sb ON sb.id = rr.source_branch_id "
            "JOIN branches tb ON tb.id = rr.target_branch_id "
            "LEFT JOIN users u ON u.id = rr.requested_by WHERE rr.id = :r"
        ),
        {"r": review_id},
    ).first()
    if row is None:
        raise NotFound()
    return dict(row._mapping)


def _event(conn, review_id: str, actor_id: str | None, kind: str, meta: dict | None = None):
    conn.execute(
        text(
            "INSERT INTO review_events (id, review_id, actor_id, kind, meta_json) "
            "VALUES (:i, :r, :a, :k, :m)"
        ),
        {"i": _uid(), "r": review_id, "a": actor_id, "k": kind,
         "m": json.dumps(meta) if meta else None},
    )


def _preview_dict(row) -> dict:
    data = dict(row._mapping)
    return {
        **data,
        "result_blocks": json.loads(data["result_snapshot"]).get("blocks", []),
        "conflicts": json.loads(data["conflicts_json"]),
        "resolutions": json.loads(data["resolutions_json"]) if data.get("resolutions_json") else {},
    }


def _current_preview(conn, review_id: str) -> dict | None:
    row = conn.execute(
        text(
            "SELECT * FROM merge_previews WHERE review_id = :r AND status = 'current' "
            "ORDER BY preview_no DESC LIMIT 1"
        ),
        {"r": review_id},
    ).first()
    return None if row is None else _preview_dict(row)


def build_preview(conn, actor_id: str, review_id: str, resolutions: dict | None = None) -> dict:
    review = _review_row(conn, review_id)
    authorize(conn, actor_id, review["case_id"], "review.request")
    resolutions = resolutions or {}
    source_head = review["source_head"]
    target_head = review["target_head"]
    if not source_head or not target_head:
        raise Conflict("Both branches need a saved version before a preview can be built.")
    base_id = revisions.merge_base(conn, source_head, target_head)
    base_blocks = revisions.load_blocks(conn, base_id)
    ours_blocks = revisions.load_blocks(conn, target_head)
    theirs_blocks = revisions.load_blocks(conn, source_head)
    merged = text_merge.merge_blocks_three_way(
        base_blocks, ours_blocks, theirs_blocks, resolutions
    )
    blocks = merged["blocks"]
    conflicts = merged["conflicts"]
    snapshot = revisions.snapshot_json(blocks)
    result_hash = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()
    conn.execute(
        text(
            "UPDATE merge_previews SET status = 'superseded' "
            "WHERE review_id = :r AND status = 'current'"
        ),
        {"r": review_id},
    )
    superseded = conn.execute(
        text(
            "UPDATE approvals SET status = 'superseded', "
            "superseded_reason = 'The combined text changed' "
            "WHERE review_id = :r AND status = 'active'"
        ),
        {"r": review_id},
    )
    if review["state"] == "Approved" or (superseded.rowcount or 0) > 0:
        conn.execute(
            text(
                "UPDATE review_requests SET state = 'In Review', updated_at = :now "
                "WHERE id = :r AND state = 'Approved'"
            ),
            {"r": review_id, "now": _now()},
        )
        if superseded.rowcount:
            _event(conn, review_id, actor_id, "approval.superseded",
                   {"reason": "preview_updated"})
    preview_no = int(
        conn.execute(
            text("SELECT COALESCE(MAX(preview_no), 0) FROM merge_previews WHERE review_id = :r"),
            {"r": review_id},
        ).scalar()
    ) + 1
    preview_id = _uid()
    conn.execute(
        text(
            "INSERT INTO merge_previews (id, review_id, preview_no, base_rev_id, "
            "source_rev_id, target_rev_id, result_snapshot, conflicts_json, "
            "resolutions_json, result_hash, status, created_by) "
            "VALUES (:i, :r, :n, :b, :s, :t, :snap, :cf, :res, :h, 'current', :u)"
        ),
        {
            "i": preview_id, "r": review_id, "n": preview_no, "b": base_id,
            "s": source_head, "t": target_head, "snap": snapshot,
            "cf": json.dumps(conflicts), "res": json.dumps(resolutions),
            "h": result_hash, "u": actor_id,
        },
    )
    conn.execute(
        text("UPDATE review_requests SET updated_at = :now WHERE id = :r"),
        {"r": review_id, "now": _now()},
    )
    return {
        "id": preview_id, "review_id": review_id, "preview_no": preview_no,
        "base_rev_id": base_id, "source_rev_id": source_head,
        "target_rev_id": target_head, "result_hash": result_hash,
        "result_blocks": blocks, "conflicts": conflicts, "resolutions": resolutions,
        "status": "current", "created_by": actor_id,
    }


def request_review(conn, *, actor_id: str, document_id: str, source_branch_id: str,
                   target_branch_id: str, due_at: str | None = None) -> str:
    document = revisions.document_for_user(conn, actor_id, document_id, "review.request")
    if source_branch_id == target_branch_id:
        raise Validation("Choose two different branches to compare.")
    for branch_id in (source_branch_id, target_branch_id):
        branch = conn.execute(
            text("SELECT id FROM branches WHERE id = :b AND document_id = :d"),
            {"b": branch_id, "d": document_id},
        ).first()
        if branch is None:
            raise NotFound()
    review_id = _uid()
    conn.execute(
        text(
            "INSERT INTO review_requests (id, case_id, document_id, source_branch_id, "
            "target_branch_id, state, requested_by, due_at) "
            "VALUES (:i, :c, :d, :s, :t, 'In Review', :u, :due)"
        ),
        {
            "i": review_id, "c": document["case_id"], "d": document_id,
            "s": source_branch_id, "t": target_branch_id, "u": actor_id, "due": due_at,
        },
    )
    _event(conn, review_id, actor_id, "review.requested")
    audit_service.record(
        conn, actor_id=actor_id, case_id=document["case_id"], action="review.request",
        object_type="review", object_id=review_id,
    )
    build_preview(conn, actor_id, review_id)
    return review_id


def save_resolutions(conn, *, actor_id: str, review_id: str, preview_id: str,
                     resolutions: list[dict]) -> dict:
    review = _review_row(conn, review_id)
    authorize(conn, actor_id, review["case_id"], "review.request")
    current = _current_preview(conn, review_id)
    if current is None or current["id"] != preview_id:
        raise Conflict("This preview is out of date. Refresh and try again.")
    mapped: dict[str, dict] = {}
    for item in resolutions:
        if not (item.get("reason") or "").strip():
            raise Validation("Give a short reason for each decision.")
        mapped[item["block_id"]] = {
            "choice": item.get("choice"),
            "custom_text": item.get("custom_text"),
            "reason": item["reason"].strip()[:500],
        }
    preview = build_preview(conn, actor_id, review_id, resolutions=mapped)
    _event(conn, review_id, actor_id, "review.resolved",
           {"preview_no": preview["preview_no"]})
    audit_service.record(
        conn, actor_id=actor_id, case_id=review["case_id"], action="review.resolve",
        object_type="review", object_id=review_id, meta={"preview_no": preview["preview_no"]},
    )
    return preview


def approve_review(conn, *, actor_id: str, review_id: str, preview_id: str) -> dict:
    review = _review_row(conn, review_id)
    authorize(conn, actor_id, review["case_id"], "review.approve")
    preview = conn.execute(
        text("SELECT * FROM merge_previews WHERE id = :p AND review_id = :r"),
        {"p": preview_id, "r": review_id},
    ).first()
    if preview is None:
        raise NotFound()
    preview_data = _preview_dict(preview)
    if preview_data["status"] != "current":
        raise Conflict("This preview is out of date. Refresh and try again.")
    existing = conn.execute(
        text(
            "SELECT * FROM approvals WHERE review_id = :r AND preview_id = :p "
            "AND status = 'active'"
        ),
        {"r": review_id, "p": preview_id},
    ).first()
    if existing is not None:
        row = dict(existing._mapping)
        return {"id": row["id"], "review_id": review_id, "preview_id": preview_id,
                "result_hash": row["result_hash"], "status": row["status"]}
    if review["state"] != "In Review":
        raise Conflict("This review is not waiting for approval.")
    if preview_data["source_rev_id"] != review["source_head"] or (
        preview_data["target_rev_id"] != review["target_head"]
    ):
        raise Conflict(
            "This preview is out of date because a branch changed. Create a new preview."
        )
    if preview_data["conflicts"]:
        raise Conflict("Resolve every difference before approving this preview.")
    conn.execute(
        text(
            "UPDATE approvals SET status = 'superseded', "
            "superseded_reason = 'Replaced by a newer approval' "
            "WHERE review_id = :r AND status = 'active'"
        ),
        {"r": review_id},
    )
    approval_id = _uid()
    conn.execute(
        text(
            "INSERT INTO approvals (id, review_id, preview_id, approver_id, base_rev_id, "
            "source_rev_id, target_rev_id, result_hash) "
            "VALUES (:i, :r, :p, :a, :b, :s, :t, :h)"
        ),
        {
            "i": approval_id, "r": review_id, "p": preview_id, "a": actor_id,
            "b": preview_data["base_rev_id"], "s": preview_data["source_rev_id"],
            "t": preview_data["target_rev_id"], "h": preview_data["result_hash"],
        },
    )
    conn.execute(
        text("UPDATE review_requests SET state = 'Approved', updated_at = :now WHERE id = :r"),
        {"r": review_id, "now": _now()},
    )
    _event(conn, review_id, actor_id, "review.approved",
           {"preview_no": preview_data["preview_no"]})
    audit_service.record(
        conn, actor_id=actor_id, case_id=review["case_id"], action="review.approve",
        object_type="review", object_id=review_id,
        meta={"result_hash": preview_data["result_hash"]},
    )
    return {"id": approval_id, "review_id": review_id, "preview_id": preview_id,
            "result_hash": preview_data["result_hash"], "status": "active"}


def request_changes(conn, *, actor_id: str, review_id: str, body: str) -> None:
    review = _review_row(conn, review_id)
    authorize(conn, actor_id, review["case_id"], "review.request_changes")
    if review["state"] not in ("In Review", "Approved"):
        raise Conflict("This review is not in a state that accepts change requests.")
    conn.execute(
        text(
            "UPDATE approvals SET status = 'superseded', "
            "superseded_reason = 'Changes were requested' "
            "WHERE review_id = :r AND status = 'active'"
        ),
        {"r": review_id},
    )
    conn.execute(
        text(
            "UPDATE review_requests SET state = 'Changes Requested', updated_at = :now "
            "WHERE id = :r"
        ),
        {"r": review_id, "now": _now()},
    )
    _event(conn, review_id, actor_id, "review.changes_requested", {"note": body})
    audit_service.record(
        conn, actor_id=actor_id, case_id=review["case_id"], action="review.request_changes",
        object_type="review", object_id=review_id,
    )


def add_review_comment(conn, *, actor_id: str, review_id: str, body: str) -> None:
    review = _review_row(conn, review_id)
    authorize(conn, actor_id, review["case_id"], "case.view")
    _event(conn, review_id, actor_id, "review.comment", {"body": body})


def on_branch_changed(conn, *, branch_id: str, actor_id: str | None = None) -> None:
    rows = conn.execute(
        text(
            "SELECT * FROM review_requests WHERE state = 'Approved' "
            "AND merged_revision_id IS NULL "
            "AND (source_branch_id = :b OR target_branch_id = :b)"
        ),
        {"b": branch_id},
    ).fetchall()
    for row in rows:
        review = dict(row._mapping)
        conn.execute(
            text(
                "UPDATE approvals SET status = 'superseded', "
                "superseded_reason = 'Branch changed' "
                "WHERE review_id = :r AND status = 'active'"
            ),
            {"r": review["id"]},
        )
        conn.execute(
            text(
                "UPDATE review_requests SET state = 'In Review', updated_at = :now "
                "WHERE id = :r"
            ),
            {"r": review["id"], "now": _now()},
        )
        _event(conn, review["id"], actor_id, "approval.superseded",
               {"reason": "branch_changed", "branch_id": branch_id})
        audit_service.record(
            conn, actor_id=actor_id, case_id=review["case_id"],
            action="review.approval.superseded", object_type="review",
            object_id=review["id"],
        )


def list_reviews(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT rr.id, rr.document_id, d.title AS document_title, rr.state, "
            "rr.source_branch_id, sb.name AS source_branch_name, "
            "rr.target_branch_id, tb.name AS target_branch_name, "
            "rr.requested_by, u.name AS requested_by_name, rr.merged_revision_id, "
            "rr.created_at, rr.updated_at "
            "FROM review_requests rr JOIN documents d ON d.id = rr.document_id "
            "JOIN branches sb ON sb.id = rr.source_branch_id "
            "JOIN branches tb ON tb.id = rr.target_branch_id "
            "LEFT JOIN users u ON u.id = rr.requested_by "
            "WHERE rr.case_id = :c ORDER BY rr.updated_at DESC"
        ),
        {"c": case_id},
    ).fetchall()
    items = []
    for row in rows:
        item = dict(row._mapping)
        approval = conn.execute(
            text(
                "SELECT a.id, a.approver_id, u.name AS approver_name, a.created_at, "
                "a.result_hash FROM approvals a LEFT JOIN users u ON u.id = a.approver_id "
                "WHERE a.review_id = :r AND a.status = 'active' LIMIT 1"
            ),
            {"r": item["id"]},
        ).first()
        item["active_approval"] = dict(approval._mapping) if approval else None
        items.append(item)
    return items


def get_review(conn, user_id: str, review_id: str) -> dict:
    review = _review_row(conn, review_id)
    authorize(conn, user_id, review["case_id"], "case.view")
    preview_row = conn.execute(
        text(
            "SELECT * FROM merge_previews WHERE review_id = :r AND status = 'current' "
            "ORDER BY preview_no DESC LIMIT 1"
        ),
        {"r": review_id},
    ).first()
    preview = _preview_dict(preview_row) if preview_row else None
    approvals = conn.execute(
        text(
            "SELECT a.*, u.name AS approver_name FROM approvals a "
            "LEFT JOIN users u ON u.id = a.approver_id "
            "WHERE a.review_id = :r ORDER BY a.created_at DESC"
        ),
        {"r": review_id},
    ).fetchall()
    approval_list = [dict(row._mapping) for row in approvals]
    active = next((a for a in approval_list if a["status"] == "active"), None)
    events = conn.execute(
        text(
            "SELECT e.id, e.actor_id, u.name AS actor_name, e.kind, e.meta_json, "
            "e.created_at FROM review_events e LEFT JOIN users u ON u.id = e.actor_id "
            "WHERE e.review_id = :r ORDER BY e.created_at, e.id"
        ),
        {"r": review_id},
    ).fetchall()
    event_list = []
    for row in events:
        data = dict(row._mapping)
        raw_meta = data.pop("meta_json", None)
        event_list.append(
            {
                "id": data["id"], "actor_id": data["actor_id"],
                "actor_name": data["actor_name"], "kind": data["kind"],
                "meta": json.loads(raw_meta) if raw_meta else None,
                "created_at": data["created_at"],
            }
        )
    previews = conn.execute(
        text(
            "SELECT id, preview_no, status, result_hash, source_rev_id, target_rev_id, "
            "base_rev_id, created_at FROM merge_previews WHERE review_id = :r "
            "ORDER BY preview_no DESC"
        ),
        {"r": review_id},
    ).fetchall()
    heads_current = bool(
        preview
        and preview["source_rev_id"] == review["source_head"]
        and preview["target_rev_id"] == review["target_head"]
    )
    safe_to_merge = bool(
        review["state"] == "Approved" and active and preview and heads_current
        and not preview["conflicts"]
    )
    stale_reason = ""
    superseded = next(
        (a for a in approval_list if a["status"] == "superseded"), None
    )
    if superseded and review["state"] != "Merged" and review["state"] != "Approved":
        if superseded.get("superseded_reason") == "Branch changed":
            stale_reason = (
                "This approval no longer applies because a branch changed. "
                "Create a new preview and approve it again."
            )
        else:
            stale_reason = (
                "This approval no longer applies because the combined text changed. "
                "Create a new preview and approve it again."
            )
    return {
        "id": review["id"],
        "case_id": review["case_id"],
        "document_id": review["document_id"],
        "document_title": review["document_title"],
        "state": review["state"],
        "source_branch_id": review["source_branch_id"],
        "source_branch_name": review["source_branch_name"],
        "target_branch_id": review["target_branch_id"],
        "target_branch_name": review["target_branch_name"],
        "requested_by_name": review["requested_by_name"],
        "due_at": review["due_at"],
        "merged_revision_id": review["merged_revision_id"],
        "created_at": review["created_at"],
        "updated_at": review["updated_at"],
        "preview": (
            {
                "id": preview["id"], "preview_no": preview["preview_no"],
                "base_rev_id": preview["base_rev_id"],
                "source_rev_id": preview["source_rev_id"],
                "target_rev_id": preview["target_rev_id"],
                "result_hash": preview["result_hash"],
                "blocks": preview["result_blocks"],
                "conflicts": preview["conflicts"],
                "resolutions": preview["resolutions"],
                "status": preview["status"],
            }
            if preview else None
        ),
        "previews": [dict(row._mapping) for row in previews],
        "active_approval": active,
        "approval_history": approval_list,
        "events": event_list,
        "safe_to_merge": safe_to_merge,
        "stale_approval_message": stale_reason,
    }
