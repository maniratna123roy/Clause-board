"""Phase 5 checks: three-way merge, review states, bound approval, atomic merge."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import text

from app.services.text_merge import merge_block_text, merge_blocks_three_way
from tests.conftest import make_document, make_fresh_team

BACKEND_DIR = Path(__file__).resolve().parents[1]
LIABILITY_PARAGRAPH = "The Seller’s aggregate liability shall not exceed INR 3,000,000."


def _block(block_id, text_value, block_type="paragraph"):
    return {"id": block_id, "type": block_type, "content": [{"t": text_value}]}


def test_merge_block_text_and_three_way_unit():
    base = [_block("b1", "Cap is INR 3,000,000."), _block("b2", "General terms.")]
    ours = [_block("b1", "Cap is INR 5,000,000."), _block("b2", "General terms.")]
    theirs = [_block("b1", "Cap is INR 4,000,000."), _block("b2", "General terms amended.")]
    result = merge_blocks_three_way(base, ours, theirs)
    assert {c["block_id"] for c in result["conflicts"]} == {"b1"}
    assert not any(c["block_id"] == "b2" for c in result["conflicts"])
    resolved = merge_blocks_three_way(
        base, ours, theirs,
        {"b1": {"choice": "theirs", "custom_text": None, "reason": "Client amendment"}},
    )
    assert resolved["conflicts"] == []
    by_id = {b["id"]: b for b in resolved["blocks"]}
    assert by_id["b1"]["content"][0]["t"] == "Cap is INR 4,000,000."
    assert by_id["b2"]["content"][0]["t"] == "General terms amended."
    delete_base = [_block("b1", "Keep me."), _block("b2", "Delete me.")]
    delete_ours = [_block("b1", "Keep me.")]
    delete_theirs = [_block("b1", "Keep me."), _block("b2", "Delete me, changed.")]
    delete_result = merge_blocks_three_way(delete_base, delete_ours, delete_theirs)
    assert any(c["type"] == "delete_modify" for c in delete_result["conflicts"])
    clean = merge_block_text("one two three", "one two three four", "zero one two three")
    assert clean["clean"] and clean["text"] == "zero one two three four"


def _setup_review(slug: str, *, delete_modify: bool = False):
    team = make_fresh_team(slug)
    partner, editor = team["partner"], team["editor"]
    blocks = [
        {"style": "Heading 2", "text": "1. Effective date"},
        "This agreement takes effect on 15 June 2027.",
        {"style": "Heading 2", "text": "2. Liability cap"},
        LIABILITY_PARAGRAPH,
        {"style": "Heading 2", "text": "3. General"},
        "General terms apply.",
    ]
    created = make_document(
        partner, team["case_id"], f"Review {slug}", blocks, logical=f"SRC-{slug.upper()}"
    )
    doc_id = created["document_id"]
    detail = partner.get(f"/api/v1/documents/{doc_id}").json()
    main_branch = detail["main_branch_id"]
    base_rev = created["revision_id"]
    liability_id = next(
        b["id"] for b in detail["blocks"] if "3,000,000" in b["content"][0]["t"]
    )
    general_id = next(
        b["id"] for b in detail["blocks"] if "General terms" in b["content"][0]["t"]
    )
    source_branch = editor.post(
        f"/api/v1/documents/{doc_id}/branches",
        json={"name": f"source-{slug}", "from_revision_id": base_rev},
    ).json()
    target_branch = partner.post(
        f"/api/v1/documents/{doc_id}/branches",
        json={"name": f"target-{slug}", "from_revision_id": base_rev},
    ).json()
    source_head = source_branch["head_revision_id"]
    target_head = target_branch["head_revision_id"]
    if delete_modify:
        commented = partner.post(
            f"/api/v1/documents/{doc_id}/branches/{target_branch['id']}/comments",
            json={
                "anchor_block_id": general_id, "quote": "General terms apply.",
                "body": "Check this paragraph before merge.",
            },
        )
        assert commented.status_code == 200, commented.text
    source_edit = editor.post(
        f"/api/v1/documents/{doc_id}/branches/{source_branch['id']}/ops",
        json={
            "op_id": f"{slug}-source-1", "base_revision_id": source_head,
            "type": "update_block", "block_id": liability_id,
            "payload": {"text": "The Seller’s aggregate liability shall not exceed INR 4,000,000."},
        },
    )
    assert source_edit.json()["outcome"] == "applied", source_edit.text
    target_payload = {"text": "The Seller’s aggregate liability shall not exceed INR 5,000,000."}
    target_op = {
        "op_id": f"{slug}-target-1", "base_revision_id": target_head,
        "type": "update_block", "block_id": liability_id, "payload": target_payload,
    }
    target_edit = partner.post(
        f"/api/v1/documents/{doc_id}/branches/{target_branch['id']}/ops", json=target_op
    )
    assert target_edit.json()["outcome"] == "applied", target_edit.text
    if delete_modify:
        second = partner.post(
            f"/api/v1/documents/{doc_id}/branches/{target_branch['id']}/ops",
            json={
                "op_id": f"{slug}-target-2",
                "base_revision_id": target_edit.json()["revision_id"],
                "type": "delete_block", "block_id": general_id, "payload": {},
            },
        )
        assert second.json()["outcome"] == "applied", second.text
        source_second = editor.post(
            f"/api/v1/documents/{doc_id}/branches/{source_branch['id']}/ops",
            json={
                "op_id": f"{slug}-source-2",
                "base_revision_id": source_edit.json()["revision_id"],
                "type": "update_block", "block_id": general_id,
                "payload": {"text": "General terms apply as amended."},
            },
        )
        assert source_second.json()["outcome"] == "applied", source_second.text
    review = editor.post(
        "/api/v1/reviews",
        json={
            "document_id": doc_id, "source_branch_id": source_branch["id"],
            "target_branch_id": target_branch["id"],
        },
    )
    assert review.status_code == 200, review.text
    review_id = review.json()["id"]
    return {
        "team": team, "doc_id": doc_id, "main_branch": main_branch,
        "base_rev": base_rev, "liability_id": liability_id, "general_id": general_id,
        "source_branch": source_branch, "target_branch": target_branch,
        "review_id": review_id,
        "source_head": source_edit.json()["revision_id"],
        "target_head": target_edit.json()["revision_id"],
    }


def _resolve_and_approve(ctx, choice="ours"):
    partner = ctx["team"]["partner"]
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    preview = detail["preview"]
    conflict_blocks = [c["block_id"] for c in preview["conflicts"]]
    resolutions = [
        {"block_id": block_id, "choice": choice, "reason": "Partner chose this wording."}
        for block_id in conflict_blocks
    ]
    resolved = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/resolutions",
        json={"preview_id": preview["id"], "resolutions": resolutions},
    )
    assert resolved.status_code == 200, resolved.text
    resolved_preview = resolved.json()
    assert resolved_preview["conflicts"] == []
    approved = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": resolved_preview["id"]},
    )
    assert approved.status_code == 200, approved.text
    return resolved_preview, approved.json()


def test_merge_conflict_move_delete():
    ctx = _setup_review("m1", delete_modify=True)
    partner = ctx["team"]["partner"]
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    assert detail["state"] == "In Review"
    assert detail["preview"]["base_rev_id"] == ctx["base_rev"]
    conflict_types = {c["type"] for c in detail["preview"]["conflicts"]}
    assert "text" in conflict_types and "delete_modify" in conflict_types
    resolutions = []
    for item in detail["preview"]["conflicts"]:
        choice = "ours" if item["block_id"] == ctx["general_id"] else "theirs"
        resolutions.append(
            {"block_id": item["block_id"], "choice": choice, "reason": "Keep this side."}
        )
    resolved = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/resolutions",
        json={"preview_id": detail["preview"]["id"], "resolutions": resolutions},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["conflicts"] == []
    preview = resolved.json()
    approval = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": preview["id"]},
    ).json()
    assert approval["status"] == "active"
    merged = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert merged.status_code == 200, merged.text
    merge_revision = merged.json()["revision_id"]
    review_after = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    assert review_after["state"] == "Merged"
    assert review_after["merged_revision_id"] == merge_revision
    revision = partner.get(f"/api/v1/revisions/{merge_revision}").json()
    assert revision["kind"] == "merge"
    assert len(revision["parents"]) == 2
    texts = [b["content"][0]["t"] for b in revision["blocks"]]
    assert any("INR 4,000,000" in t for t in texts)
    assert "General terms apply." not in texts
    assert "General terms apply as amended." not in texts
    comments = partner.get(
        f"/api/v1/documents/{ctx['doc_id']}/branches/{ctx['target_branch']['id']}/comments"
    ).json()["items"]
    assert comments and comments[0]["location_status"] == "unresolved"
    export = partner.get(
        f"/api/v1/documents/{ctx['doc_id']}/export", params={"revision_id": merge_revision}
    )
    assert export.status_code == 200
    assert export.headers["x-export-approved"] == "true"
    invariants = partner.get("/api/v1/dev/invariants").json()
    assert invariants["ok"] is True
    _ = preview


def test_remerge_uses_new_base():
    ctx = _setup_review("m2")
    partner, editor = ctx["team"]["partner"], ctx["team"]["editor"]
    _resolve_and_approve(ctx, choice="ours")
    merged = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert merged.status_code == 200, merged.text
    merge_revision = merged.json()["revision_id"]
    merge_rev = partner.get(f"/api/v1/revisions/{merge_revision}").json()
    second = editor.post(
        "/api/v1/reviews",
        json={
            "document_id": ctx["doc_id"],
            "source_branch_id": ctx["source_branch"]["id"],
            "target_branch_id": ctx["target_branch"]["id"],
        },
    )
    assert second.status_code == 200, second.text
    second_detail = partner.get(f"/api/v1/reviews/{second.json()['id']}").json()
    assert second_detail["preview"]["base_rev_id"] == ctx["source_head"]
    assert second_detail["preview"]["conflicts"] == []
    result_texts = [b["content"][0]["t"] for b in second_detail["preview"]["blocks"]]
    merged_texts = [b["content"][0]["t"] for b in merge_rev["blocks"]]
    assert result_texts == merged_texts
    assert second_detail["preview"]["result_hash"] == merge_rev["content_hash"]


def test_old_approval_rejected_branch_change():
    ctx = _setup_review("m3")
    partner, editor = ctx["team"]["partner"], ctx["team"]["editor"]
    _resolve_and_approve(ctx, choice="ours")
    assert partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()["state"] == "Approved"
    changed = editor.post(
        f"/api/v1/documents/{ctx['doc_id']}/branches/{ctx['source_branch']['id']}/ops",
        json={
            "op_id": "m3-late-edit", "base_revision_id": ctx["source_head"],
            "type": "update_block", "block_id": ctx["general_id"],
            "payload": {"text": "General terms changed after approval."},
        },
    )
    assert changed.json()["outcome"] == "applied", changed.text
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    assert detail["state"] == "In Review"
    assert detail["active_approval"] is None
    assert detail["stale_approval_message"]
    statuses = {a["status"] for a in detail["approval_history"]}
    assert "superseded" in statuses
    denied = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert denied.status_code == 409


def test_old_approval_rejected_result_change():
    ctx = _setup_review("m4")
    partner = ctx["team"]["partner"]
    preview, approval = _resolve_and_approve(ctx, choice="ours")
    assert approval["preview_id"] == preview["id"]
    # change the resolution on the same preview: combined wording changes, branches do not
    changed = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/resolutions",
        json={
            "preview_id": preview["id"],
            "resolutions": [
                {"block_id": ctx["liability_id"], "choice": "theirs",
                 "reason": "Use the source wording instead."}
            ],
        },
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["result_hash"] != preview["result_hash"]
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    assert detail["state"] == "In Review"
    assert detail["active_approval"] is None
    assert detail["stale_approval_message"]
    denied = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert denied.status_code == 409


def test_double_approve_merge_idempotent():
    ctx = _setup_review("m5")
    partner = ctx["team"]["partner"]
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    preview_id = detail["preview"]["conflicts"]
    assert preview_id
    resolved = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/resolutions",
        json={
            "preview_id": detail["preview"]["id"],
            "resolutions": [
                {"block_id": c["block_id"], "choice": "ours", "reason": "Keep target."}
                for c in detail["preview"]["conflicts"]
            ],
        },
    ).json()
    first = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": resolved["id"]},
        headers={"Idempotency-Key": "approve-key-1"},
    )
    assert first.status_code == 200, first.text
    second = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": resolved["id"]},
        headers={"Idempotency-Key": "approve-key-1"},
    )
    assert second.json()["id"] == first.json()["id"]
    third = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": resolved["id"]},
    )
    assert third.status_code == 200, third.text
    assert third.json()["id"] == first.json()["id"]
    merged = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/merge",
        headers={"Idempotency-Key": "merge-key-1"},
    )
    assert merged.status_code == 200, merged.text
    merged_again = partner.post(
        f"/api/v1/reviews/{ctx['review_id']}/merge",
        headers={"Idempotency-Key": "merge-key-1"},
    )
    assert merged_again.json()["revision_id"] == merged.json()["revision_id"]
    merged_no_key = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert merged_no_key.status_code == 200
    assert merged_no_key.json()["revision_id"] == merged.json()["revision_id"]
    assert merged_no_key.json()["already_merged"] is True
    from app.db import connection as db

    with db.read() as conn:
        records = conn.execute(
            text("SELECT COUNT(*) FROM merge_records WHERE review_id = :r"),
            {"r": ctx["review_id"]},
        ).scalar()
        assert int(records) == 1
        merge_revisions = conn.execute(
            text("SELECT COUNT(*) FROM revisions WHERE branch_id = :b AND kind = 'merge'"),
            {"b": ctx["target_branch"]["id"]},
        ).scalar()
        assert int(merge_revisions) == 1
    assert partner.get("/api/v1/dev/invariants").json()["ok"] is True


def test_merge_crash_atomic():
    ctx = _setup_review("m6")
    partner = ctx["team"]["partner"]
    _resolve_and_approve(ctx, choice="ours")
    script = (
        "import os\n"
        "from app.db import connection as db\n"
        "from app.services import merge\n"
        "with db.write_tx() as conn:\n"
        "    merge.execute_merge(conn, actor_id=ACTOR, review_id=REVIEW)\n"
        "os._exit(0)\n"
    )
    code = (
        f"ACTOR = {ctx['team']['partner_id']!r}\nREVIEW = {ctx['review_id']!r}\n" + script
    )
    env = os.environ.copy()
    env["DEV_TOOLS"] = "1"
    env["FAULT_INJECT"] = "merge_before_commit"
    crashed = subprocess.run(
        [sys.executable, "-c", code], cwd=str(BACKEND_DIR), env=env,
        capture_output=True, text=True, timeout=60,
    )
    assert crashed.returncode == 1, crashed.stderr
    detail = partner.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    assert detail["state"] == "Approved"
    assert detail["merged_revision_id"] is None
    assert detail["active_approval"] is not None
    from app.db import connection as db

    with db.read() as conn:
        records = conn.execute(
            text("SELECT COUNT(*) FROM merge_records WHERE review_id = :r"),
            {"r": ctx["review_id"]},
        ).scalar()
        assert int(records) == 0
        revisions = conn.execute(
            text("SELECT COUNT(*) FROM revisions WHERE branch_id = :b AND kind = 'merge'"),
            {"b": ctx["target_branch"]["id"]},
        ).scalar()
        assert int(revisions) == 0
    assert partner.get("/api/v1/dev/invariants").json()["ok"] is True
    merged = partner.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert merged.status_code == 200, merged.text
    assert merged.json()["already_merged"] is False
    assert partner.get("/api/v1/dev/invariants").json()["ok"] is True


def test_review_requires_partner_to_approve():
    ctx = _setup_review("m7")
    editor = ctx["team"]["editor"]
    detail = editor.get(f"/api/v1/reviews/{ctx['review_id']}").json()
    resolved = editor.post(
        f"/api/v1/reviews/{ctx['review_id']}/resolutions",
        json={
            "preview_id": detail["preview"]["id"],
            "resolutions": [
                {"block_id": c["block_id"], "choice": "ours", "reason": "Editor choice."}
                for c in detail["preview"]["conflicts"]
            ],
        },
    ).json()
    denied = editor.post(
        f"/api/v1/reviews/{ctx['review_id']}/approve",
        json={"preview_id": resolved["id"]},
    )
    assert denied.status_code == 403
    merge_denied = editor.post(f"/api/v1/reviews/{ctx['review_id']}/merge")
    assert merge_denied.status_code in (403, 409)
    _ = (json, pytest, merge_block_text)
