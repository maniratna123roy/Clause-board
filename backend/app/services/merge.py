"""Atomic merge transaction and invariant checks."""

import hashlib
import json
import uuid

from sqlalchemy import text

from app.core.errors import Conflict, NotFound
from app.db import connection as db
from app.security.authorize import authorize
from app.services import audit as audit_service
from app.services import revisions, text_merge


def _uid() -> str:
    return uuid.uuid4().hex


def _approver_still_partner(conn, approver_id: str, case_id: str) -> bool:
    row = conn.execute(
        text(
            "SELECT 1 FROM case_memberships cm "
            "JOIN cases c ON c.id = cm.case_id "
            "JOIN firm_memberships fm ON fm.user_id = cm.user_id AND fm.firm_id = c.firm_id "
            "WHERE cm.user_id = :u AND cm.case_id = :c AND cm.role = 'partner' "
            "AND cm.status = 'active' AND fm.status = 'active'"
        ),
        {"u": approver_id, "c": case_id},
    ).first()
    return row is not None


def execute_merge(conn, *, actor_id: str, review_id: str) -> dict:
    review_row = conn.execute(
        text("SELECT * FROM review_requests WHERE id = :r"), {"r": review_id}
    ).first()
    if review_row is None:
        raise NotFound()
    review = dict(review_row._mapping)
    authorize(conn, actor_id, review["case_id"], "merge.execute")
    if review["merged_revision_id"]:
        return {"review_id": review_id, "revision_id": review["merged_revision_id"],
                "already_merged": True}
    if review["state"] != "Approved":
        raise Conflict("Only an approved review can be merged.")
    approval_row = conn.execute(
        text(
            "SELECT * FROM approvals WHERE review_id = :r AND status = 'active' "
            "ORDER BY created_at DESC LIMIT 1"
        ),
        {"r": review_id},
    ).first()
    if approval_row is None:
        raise Conflict("There is no active approval for this review.")
    approval = dict(approval_row._mapping)
    if not _approver_still_partner(conn, approval["approver_id"], review["case_id"]):
        raise Conflict("The approver no longer has partner access on this case.")
    preview_row = conn.execute(
        text("SELECT * FROM merge_previews WHERE id = :p AND review_id = :r"),
        {"p": approval["preview_id"], "r": review_id},
    ).first()
    if preview_row is None:
        raise Conflict("The approved preview is missing.")
    preview = dict(preview_row._mapping)
    if preview["status"] != "current":
        raise Conflict("This approval no longer applies because the combined text changed.")
    base_id = revisions.merge_base(conn, approval["source_rev_id"], approval["target_rev_id"])
    if base_id != approval["base_rev_id"]:
        raise Conflict("The shared starting version changed. Create a new preview.")
    source_branch = conn.execute(
        text("SELECT head_revision_id FROM branches WHERE id = :b"),
        {"b": review["source_branch_id"]},
    ).first()
    target_branch = conn.execute(
        text("SELECT head_revision_id FROM branches WHERE id = :b"),
        {"b": review["target_branch_id"]},
    ).first()
    if (
        source_branch is None or target_branch is None
        or source_branch[0] != approval["source_rev_id"]
        or target_branch[0] != approval["target_rev_id"]
    ):
        raise Conflict(
            "This approval no longer applies because a branch changed. "
            "Create a new preview and approve it again."
        )
    resolutions = json.loads(preview["resolutions_json"]) if preview["resolutions_json"] else {}
    merged = text_merge.merge_blocks_three_way(
        revisions.load_blocks(conn, approval["base_rev_id"]),
        revisions.load_blocks(conn, approval["target_rev_id"]),
        revisions.load_blocks(conn, approval["source_rev_id"]),
        resolutions,
    )
    if merged["conflicts"]:
        raise Conflict("Resolve every difference before merging.")
    snapshot = revisions.snapshot_json(merged["blocks"])
    result_hash = hashlib.sha256(snapshot.encode("utf-8")).hexdigest()
    if result_hash != approval["result_hash"]:
        raise Conflict(
            "The combined wording changed after approval. "
            "Create a new preview and approve it again."
        )
    new_revision = revisions.create_revision(
        conn,
        document_id=review["document_id"],
        branch_id=review["target_branch_id"],
        blocks=merged["blocks"],
        kind="merge",
        author_id=actor_id,
        note="Merged approved branches",
        parents=[approval["target_rev_id"], approval["source_rev_id"]],
    )
    revisions.cas_head(
        conn, review["target_branch_id"], approval["target_rev_id"], new_revision
    )
    conn.execute(
        text(
            "UPDATE review_requests SET state = 'Merged', merged_revision_id = :rev, "
            "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = :r"
        ),
        {"rev": new_revision, "r": review_id},
    )
    conn.execute(
        text("UPDATE approvals SET status = 'consumed' WHERE id = :a"),
        {"a": approval["id"]},
    )
    conn.execute(
        text(
            "INSERT INTO merge_records (id, review_id, revision_id, approval_id, "
            "base_rev_id, source_rev_id, target_rev_id, merged_by, resolutions_json) "
            "VALUES (:i, :r, :rev, :a, :b, :s, :t, :u, :res)"
        ),
        {
            "i": _uid(), "r": review_id, "rev": new_revision, "a": approval["id"],
            "b": approval["base_rev_id"], "s": approval["source_rev_id"],
            "t": approval["target_rev_id"], "u": actor_id,
            "res": json.dumps(resolutions),
        },
    )
    _rehome_comments(conn, review, merged["blocks"])
    audit_service.record(
        conn, actor_id=actor_id, case_id=review["case_id"], action="review.merge",
        object_type="review", object_id=review_id, revision_id=new_revision,
        meta={"result_hash": result_hash},
    )
    db.fault_point("merge_before_commit")
    return {"review_id": review_id, "revision_id": new_revision, "already_merged": False}


def _rehome_comments(conn, review: dict, blocks: list[dict]) -> None:
    from app.services import comments

    conn.execute(
        text(
            "UPDATE comments SET branch_id = :target "
            "WHERE document_id = :d AND branch_id IN (:source, :target)"
            "AND branch_id != :target"
        ),
        {
            "target": review["target_branch_id"], "source": review["source_branch_id"],
            "d": review["document_id"],
        },
    )
    comments.reanchor_comments(
        conn, document_id=review["document_id"],
        branch_id=review["target_branch_id"], blocks=blocks,
    )


def check_invariants(conn) -> dict:
    issues: list[str] = []
    rows = conn.execute(
        text(
            "SELECT b.id, b.document_id, b.head_revision_id FROM branches b"
        )
    ).fetchall()
    for branch_id, document_id, head in rows:
        if head is None:
            continue
        rev = conn.execute(
            text("SELECT document_id FROM revisions WHERE id = :r"), {"r": head}
        ).first()
        if rev is None:
            issues.append(f"branch {branch_id} head missing")
        elif rev[0] != document_id:
            issues.append(f"branch {branch_id} head belongs to another document")
    revisions_all = conn.execute(
        text("SELECT id, kind FROM revisions")
    ).fetchall()
    for revision_id, kind in revisions_all:
        count = conn.execute(
            text("SELECT COUNT(*) FROM revision_parents WHERE revision_id = :r"),
            {"r": revision_id},
        ).scalar()
        if kind == "merge" and int(count) != 2:
            issues.append(f"merge revision {revision_id} has {count} parents")
        if kind != "merge" and int(count) > 1:
            issues.append(f"revision {revision_id} has too many parents")
    merges = conn.execute(
        text(
            "SELECT m.review_id, m.revision_id, m.approval_id, rr.state, "
            "rr.merged_revision_id, a.status FROM merge_records m "
            "JOIN review_requests rr ON rr.id = m.review_id "
            "JOIN approvals a ON a.id = m.approval_id"
        )
    ).fetchall()
    for review_id, revision_id, approval_id, state, merged_rev, approval_status in merges:
        if state != "Merged":
            issues.append(f"merge record for {review_id} but review state {state}")
        if merged_rev != revision_id:
            issues.append(f"merge record revision mismatch for {review_id}")
        if approval_status != "consumed":
            issues.append(f"approval {approval_id} not consumed after merge")
        kind_row = conn.execute(
            text("SELECT kind FROM revisions WHERE id = :r"), {"r": revision_id}
        ).first()
        if kind_row is None or kind_row[0] != "merge":
            issues.append(f"merge revision {revision_id} has wrong kind")
    merged_without_record = conn.execute(
        text(
            "SELECT rr.id FROM review_requests rr "
            "LEFT JOIN merge_records m ON m.review_id = rr.id "
            "WHERE rr.merged_revision_id IS NOT NULL AND m.id IS NULL"
        )
    ).fetchall()
    for (review_id,) in merged_without_record:
        issues.append(f"review {review_id} merged without a merge record")
    active_wrong = conn.execute(
        text(
            "SELECT a.id FROM approvals a JOIN review_requests rr ON rr.id = a.review_id "
            "WHERE a.status = 'active' AND rr.state != 'Approved'"
        )
    ).fetchall()
    for (approval_id,) in active_wrong:
        issues.append(f"approval {approval_id} active on a non-approved review")
    return {"ok": not issues, "issues": issues}
