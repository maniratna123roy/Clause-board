"""Phase 6 checks: the eight AI scenarios and normal-revision acceptance."""

from sqlalchemy import text

from tests.conftest import make_document, make_fresh_team

EXAMPLE = (
    "The Seller’s aggregate liability under this agreement shall not exceed "
    "INR 3,000,000 in the aggregate."
)


def _setup(slug: str, *, actor_key: str = "partner"):
    team = make_fresh_team(slug)
    actor = team[actor_key]
    created = make_document(
        actor, team["case_id"], f"AI {slug}", [EXAMPLE, "Subject to review."],
        logical=f"SRC-{slug.upper()}",
    )
    detail = actor.get(f"/api/v1/documents/{created['document_id']}").json()
    block = next(b for b in detail["blocks"] if "aggregate liability" in b["content"][0]["t"])
    return team, created, detail, block


def _rewrite(actor, team, created, block, *, scenario="NORMAL", instruction=None,
             context_item_ids=None):
    response = actor.post(
        "/api/v1/ai/rewrite",
        json={
            "case_id": team["case_id"], "document_id": created["document_id"],
            "branch_id": created["branch_id"], "block_id": block["id"],
            "start": 0, "end": 0, "instruction": instruction or "Tighten this sentence.",
            "context_item_ids": context_item_ids or [], "scenario": scenario,
        },
    )
    return response


def _release(actor, request_id, duplicate=False):
    return actor.post(
        "/api/v1/dev/ai/release", json={"request_id": request_id, "duplicate": duplicate}
    )


def _request(actor, request_id):
    response = actor.get(f"/api/v1/ai/requests/{request_id}")
    assert response.status_code == 200, response.text
    return response.json()


def test_ai_normal_and_accept_is_normal_revision():
    team, created, detail, block = _setup("ai1")
    partner = team["partner"]
    response = _rewrite(partner, team, created, block, scenario="NORMAL")
    assert response.status_code == 200, response.text
    request = response.json()
    assert request["status"] == "waiting_for_review"
    assert request["reply"]["disposition"] == "proposal"
    assert "total liability" in request["reply"]["body"]
    doc_id, branch_id = created["document_id"], created["branch_id"]
    revisions_before = len(
        partner.get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    accepted = partner.post(f"/api/v1/ai/requests/{request['id']}/accept")
    assert accepted.status_code == 200, accepted.text
    revision_id = accepted.json()["revision_id"]
    assert revision_id
    after = partner.get(f"/api/v1/documents/{doc_id}").json()
    assert after["head_revision_id"] == revision_id
    first_block = next(b for b in after["blocks"] if b["id"] == block["id"])
    assert "total liability" in first_block["content"][0]["t"]
    revision = partner.get(f"/api/v1/revisions/{revision_id}").json()
    assert revision["kind"] == "ai"
    revisions_after = len(
        partner.get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    assert revisions_after == revisions_before + 1
    again = partner.post(f"/api/v1/ai/requests/{request['id']}/accept")
    assert again.status_code == 200
    assert again.json()["revision_id"] == revision_id
    assert len(partner.get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]) == (
        revisions_after
    )
    final = _request(partner, request["id"])
    assert final["status"] == "completed" and final["outcome"] == "accepted"
    _ = branch_id


def test_ai_delayed_result_rejected_after_edit():
    team, created, detail, block = _setup("ai2")
    partner = team["partner"]
    response = _rewrite(partner, team, created, block, scenario="DELAYED_RESULT")
    request = response.json()
    assert request["status"] == "running", request
    edited = partner.post(
        f"/api/v1/documents/{created['document_id']}/branches/{created['branch_id']}/ops",
        json={
            "op_id": "ai2-edit", "base_revision_id": detail["head_revision_id"],
            "type": "update_block", "block_id": block["id"],
            "payload": {"text": EXAMPLE.replace("3,000,000", "6,000,000")},
        },
    )
    assert edited.json()["outcome"] == "applied", edited.text
    released = _release(partner, request["id"])
    assert released.status_code == 200, released.text
    assert released.json()["disposition"] == "discarded_stale_input"
    after = _request(partner, request["id"])
    assert after["status"] == "failed"
    assert after["error_code"] == "STALE_INPUT"
    assert after["reply"]["disposition"] == "discarded_stale_input"
    head = partner.get(f"/api/v1/documents/{created['document_id']}").json()
    head_block = next(b for b in head["blocks"] if b["id"] == block["id"])
    assert "6,000,000" in head_block["content"][0]["t"]


def test_ai_duplicate_result():
    team, created, _detail, block = _setup("ai3")
    partner = team["partner"]
    request = _rewrite(partner, team, created, block, scenario="DUPLICATE_RESULT").json()
    released = _release(partner, request["id"], duplicate=True)
    assert released.status_code == 200, released.text
    body = released.json()
    assert body["disposition"] == "proposal"
    assert body["duplicate"]["disposition"] == "duplicate_ignored"
    from app.db import connection as db

    with db.read() as conn:
        proposals = conn.execute(
            text(
                "SELECT COUNT(*) FROM ai_replies WHERE request_id = :r "
                "AND disposition = 'proposal'"
            ),
            {"r": request["id"]},
        ).scalar()
        assert int(proposals) == 1


def test_ai_cancelled():
    team, created, _detail, block = _setup("ai4")
    partner = team["partner"]
    request = _rewrite(partner, team, created, block, scenario="CANCELLED").json()
    cancelled = partner.post(f"/api/v1/ai/requests/{request['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    released = _release(partner, request["id"]).json()
    assert released["disposition"] == "discarded_cancelled"
    after = _request(partner, request["id"])
    assert after["status"] == "cancelled"


def test_ai_retry_old_reply():
    team, created, _detail, block = _setup("ai5")
    partner = team["partner"]
    request = _rewrite(partner, team, created, block, scenario="RETRY_OLD_REPLY").json()
    partner.post(f"/api/v1/ai/requests/{request['id']}/cancel")
    retried = partner.post(f"/api/v1/ai/requests/{request['id']}/retry")
    assert retried.status_code == 200, retried.text
    assert retried.json()["status"] == "running"
    old = _release(partner, request["id"]).json()
    assert old["disposition"] == "discarded_old_attempt"
    fresh = _release(partner, request["id"]).json()
    assert fresh["disposition"] == "proposal"
    after = _request(partner, request["id"])
    assert after["status"] == "waiting_for_review"
    assert after["reply"]["disposition"] == "proposal"
    from app.db import connection as db

    with db.read() as conn:
        attempts = conn.execute(
            text("SELECT COUNT(*) FROM ai_attempts WHERE request_id = :r"),
            {"r": request["id"]},
        ).scalar()
        assert int(attempts) == 2


def test_ai_access_removed():
    team, created, _detail, block = _setup("ai6", actor_key="editor")
    partner, editor = team["partner"], team["editor"]
    request = _rewrite(editor, team, created, block, scenario="DELAYED_RESULT").json()
    assert request["status"] == "running"
    removed = partner.delete(
        f"/api/v1/cases/{team['case_id']}/members/{team['editor_id']}"
    )
    assert removed.status_code == 200
    released = _release(partner, request["id"]).json()
    assert released["disposition"] == "discarded_access_removed"
    from app.db import connection as db

    with db.read() as conn:
        row = conn.execute(
            text("SELECT status, error_code FROM ai_requests WHERE id = :r"),
            {"r": request["id"]},
        ).first()
        assert row[0] == "failed"
        assert row[1] == "ACCESS_REMOVED"


def test_ai_context_removed():
    team, created, _detail, block = _setup("ai7")
    partner = team["partner"]
    context = partner.post(
        f"/api/v1/cases/{team['case_id']}/context",
        json={"body": "Prefer plain English wording."},
    )
    assert context.status_code == 200, context.text
    context_id = context.json()["id"]
    request = _rewrite(
        partner, team, created, block, scenario="CONTEXT_REMOVED",
        context_item_ids=[context_id],
    ).json()
    assert request["status"] == "running"
    updated = partner.patch(
        f"/api/v1/context/{context_id}", json={"body": "Prefer shorter sentences."}
    )
    assert updated.status_code == 200
    assert updated.json()["version"] == 2
    released = _release(partner, request["id"]).json()
    assert released["disposition"] == "discarded_context_changed"
    from app.db import connection as db

    with db.read() as conn:
        row = conn.execute(
            text("SELECT status, error_code FROM ai_requests WHERE id = :r"),
            {"r": request["id"]},
        ).first()
        assert row[0] == "failed"
        assert row[1] == "CONTEXT_CHANGED"


def test_ai_failed_and_retry():
    team, created, _detail, block = _setup("ai8")
    partner = team["partner"]
    response = _rewrite(partner, team, created, block, scenario="FAILED")
    assert response.status_code == 200, response.text
    request = response.json()
    assert request["status"] == "failed"
    assert request["error_code"] == "PROVIDER_FAILED"
    retried = partner.post(f"/api/v1/ai/requests/{request['id']}/retry")
    assert retried.status_code == 200, retried.text
    assert retried.json()["status"] == "failed"
    from app.db import connection as db

    with db.read() as conn:
        attempts = conn.execute(
            text("SELECT COUNT(*) FROM ai_attempts WHERE request_id = :r"),
            {"r": request["id"]},
        ).scalar()
        assert int(attempts) == 2


def test_ai_reject_undo_and_feedback():
    team, created, detail, block = _setup("ai9")
    partner = team["partner"]
    doc_id = created["document_id"]
    rejected = _rewrite(partner, team, created, block, scenario="NORMAL").json()
    reject = partner.post(f"/api/v1/ai/requests/{rejected['id']}/reject")
    assert reject.status_code == 200
    rejected_view = _request(partner, rejected["id"])
    assert rejected_view["status"] == "completed" and rejected_view["outcome"] == "rejected"
    head_after_reject = partner.get(f"/api/v1/documents/{doc_id}").json()
    assert head_after_reject["head_revision_id"] == detail["head_revision_id"]
    accepted_request = _rewrite(partner, team, created, block, scenario="NORMAL").json()
    accepted = partner.post(f"/api/v1/ai/requests/{accepted_request['id']}/accept")
    assert accepted.status_code == 200, accepted.text
    undo = partner.post(f"/api/v1/ai/requests/{accepted_request['id']}/undo")
    assert undo.status_code == 200, undo.text
    restored = partner.get(f"/api/v1/documents/{doc_id}").json()
    restored_block = next(b for b in restored["blocks"] if b["id"] == block["id"])
    assert restored_block["content"][0]["t"] == EXAMPLE
    second_undo = partner.post(f"/api/v1/ai/requests/{accepted_request['id']}/undo")
    assert second_undo.status_code == 409
    feedback = partner.post(
        f"/api/v1/ai/requests/{accepted_request['id']}/feedback",
        json={"rating": "up", "note": "Useful rewrite."},
    )
    assert feedback.status_code == 200
    context_list = partner.get(f"/api/v1/cases/{team['case_id']}/context").json()["items"]
    assert context_list == []
