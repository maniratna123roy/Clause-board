"""Phase 2 checks: block model, edits, conflicts, revisions, DOCX round-trip."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.services.text_merge import merge_block_text
from tests.conftest import make_document

SAHYADRI = "case-sahyadri"
HINDI_LINE = "सूचना की अवधि अभी तय नहीं हुई है।"


def _doc(maya, title="Phase two draft", blocks=None):
    blocks = blocks or [
        {"style": "Heading 1", "text": "Draft agreement"},
        "The Seller’s aggregate liability under this agreement shall not exceed INR 3,000,000.",
        "Subject to review.",
    ]
    return make_document(maya, SAHYADRI, title, blocks)


def _blocks(client, doc_id, branch_id):
    return client.get(
        f"/api/v1/documents/{doc_id}", params={"branch": branch_id}
    ).json()["blocks"]


def test_text_merge_pure():
    base = "Agreement on 15 June 2027. Liability ends here."
    server = "Agreement on 15 June 2027. Liability ends here. Server note."
    client = "Final agreement on 15 June 2027. Liability ends here."
    merged = merge_block_text(base, server, client)
    assert merged["clean"] is True
    assert "Final agreement" in merged["text"] and "Server note." in merged["text"]
    overlap = merge_block_text(
        "The cap is INR 3,000,000.", "The cap is INR 4,000,000.",
        "The cap is INR 5,000,000.",
    )
    assert overlap["clean"] is False
    hindi = merge_block_text("सूचना की अवधि है।", "सूचना की अवधि है।", "सूचना की अवधि है।")
    assert hindi["clean"] and hindi["text"] == "सूचना की अवधि है।"


def test_docx_roundtrip_hindi_note(maya):
    blocks = [
        {"style": "Heading 1", "text": "Client note"},
        {"runs": [("Notice: ", ["bold"]), ("not fixed.", ["italic"])]},
        HINDI_LINE,
        {"style": "List Number", "text": "Review the liability clause."},
        {"style": "List Bullet", "text": "Share only approved summaries."},
    ]
    created = _doc(maya, "Roundtrip note", blocks)
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = _blocks(maya, doc_id, branch_id)
    assert any(
        span.get("t") == HINDI_LINE
        for block in head for span in block["content"]
    )
    # small edit then export and re-import
    target = head[1]
    full_text = "".join(span["t"] for span in target["content"])
    new_text = full_text.replace("Notice: ", "Notice period: ")
    edited = maya.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "roundtrip-edit-1",
            "base_revision_id": created["revision_id"],
            "type": "update_block",
            "block_id": target["id"],
            "payload": {"content": [{"t": new_text}]},
        },
    )
    assert edited.status_code == 200, edited.text
    export = maya.get(f"/api/v1/documents/{doc_id}/export")
    assert export.status_code == 200
    assert export.headers["x-export-approved"] == "false"
    from app.services.docx_io import block_text, import_docx

    reimported, _warnings = import_docx(export.content)
    assert len(reimported) == len(blocks)
    assert [b["type"] for b in reimported] == [
        "heading", "paragraph", "paragraph", "list_item", "list_item"
    ]
    assert reimported[3]["list"] == "ordered"
    assert reimported[4]["list"] == "bullet"
    joined = "\n".join(block_text(b) for b in reimported)
    assert HINDI_LINE in joined
    assert "Notice period: not fixed." in joined


def test_revisions_immutable_restore(maya):
    created = _doc(maya, "Restore draft")
    doc_id, branch_id, rev1 = created["document_id"], created["branch_id"], created["revision_id"]
    head = _blocks(maya, doc_id, branch_id)
    block = head[2]
    edited = maya.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "restore-edit-1",
            "base_revision_id": rev1,
            "type": "update_block",
            "block_id": block["id"],
            "payload": {"text": "Changed before restore."},
        },
    )
    assert edited.json()["outcome"] == "applied"
    with pytest.raises(IntegrityError):
        from app.db import connection as db

        with db.write_tx() as conn:
            conn.execute(
                text("UPDATE revisions SET note = 'tampered' WHERE id = :r"), {"r": rev1}
            )
    restored = maya.post(f"/api/v1/revisions/{rev1}/restore")
    assert restored.status_code == 200, restored.text
    new_rev = restored.json()["revision_id"]
    assert new_rev != rev1
    detail = maya.get(f"/api/v1/revisions/{new_rev}").json()
    assert detail["kind"] == "restore"
    old_blocks = maya.get(f"/api/v1/revisions/{rev1}").json()["blocks"]
    assert [b["content"] for b in detail["blocks"]] == [b["content"] for b in old_blocks]
    history = maya.get(f"/api/v1/documents/{doc_id}/revisions", params={"branch": branch_id}).json()
    ids = {item["id"] for item in history["items"]}
    assert {rev1, new_rev}.issubset(ids)


def test_apply_edit_idempotent(maya):
    created = _doc(maya, "Idempotent draft")
    doc_id, branch_id, rev1 = created["document_id"], created["branch_id"], created["revision_id"]
    head = _blocks(maya, doc_id, branch_id)
    block = head[1]
    payload = {
        "op_id": "idem-op-1",
        "base_revision_id": rev1,
        "type": "update_block",
        "block_id": block["id"],
        "payload": {"text": "The total liability cap is INR 4,000,000."},
    }
    first = maya.post(f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops", json=payload)
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["outcome"] == "applied"
    count_after_first = len(
        maya.get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    second = maya.post(f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops", json=payload)
    second_body = second.json()
    assert second_body["outcome"] == "duplicate"
    assert second_body["revision_id"] == first_body["revision_id"]
    count_after_second = len(
        maya.get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    assert count_after_second == count_after_first


def test_apply_edit_permission_inside_tx(maya, kabir):
    created = _doc(maya, "Reviewer refused draft")
    doc_id, branch_id, rev1 = created["document_id"], created["branch_id"], created["revision_id"]
    head = _blocks(maya, doc_id, branch_id)
    denied = kabir.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "reviewer-op-1",
            "base_revision_id": rev1,
            "type": "update_block",
            "block_id": head[1]["id"],
            "payload": {"text": "Reviewer must not edit."},
        },
    )
    assert denied.status_code == 403
    assert maya.get(f"/api/v1/documents/{doc_id}").status_code == 200


def test_stale_op_creates_conflict_and_resolution(maya, arjun):
    created = _doc(maya, "Conflict draft")
    doc_id, branch_id, rev1 = created["document_id"], created["branch_id"], created["revision_id"]
    head = _blocks(maya, doc_id, branch_id)
    block_id = head[1]["id"]
    first = arjun.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "conflict-a",
            "base_revision_id": rev1,
            "type": "update_block",
            "block_id": block_id,
            "payload": {"text": "The cap is INR 4,000,000."},
        },
    )
    assert first.json()["outcome"] == "applied"
    second = maya.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "conflict-b",
            "base_revision_id": rev1,
            "type": "update_block",
            "block_id": block_id,
            "payload": {"text": "The cap is INR 5,000,000."},
        },
    )
    assert second.json()["outcome"] == "conflict"
    conflict_id = second.json()["conflict_id"]
    open_conflicts = maya.get(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/conflicts"
    ).json()["items"]
    row = next(item for item in open_conflicts if item["id"] == conflict_id)
    assert row["client_text"] == "The cap is INR 5,000,000."
    assert row["server_text"] == "The cap is INR 4,000,000."
    assert "INR 3,000,000" in row["base_text"]
    # head is unchanged by the conflict
    still = _blocks(maya, doc_id, branch_id)
    assert still[1]["content"][0]["t"] == "The cap is INR 4,000,000."
    resolved = maya.post(
        f"/api/v1/conflicts/{conflict_id}/resolve",
        json={"choice": "mine", "reason": "Partner decided the higher cap."},
    )
    assert resolved.status_code == 200, resolved.text
    after = _blocks(maya, doc_id, branch_id)
    assert after[1]["content"][0]["t"] == "The cap is INR 5,000,000."
    resolved_list = maya.get(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/conflicts",
        params={"status": "resolved"},
    ).json()["items"]
    assert any(item["id"] == conflict_id for item in resolved_list)


def test_docx_import_warnings_and_seed_documents(maya):
    documents = maya.get(f"/api/v1/cases/{SAHYADRI}/documents").json()["items"]
    titles = {item["title"] for item in documents}
    assert {"Acquisition agreement", "Bilingual client note"}.issubset(titles)
    seeded = next(item for item in documents if item["title"] == "Acquisition agreement")
    detail = maya.get(f"/api/v1/documents/{seeded['id']}").json()
    assert detail["blocks"]
    assert detail["head_revision_id"] == seeded["head_revision_id"]
    export = maya.get(f"/api/v1/documents/{seeded['id']}/export")
    assert export.status_code == 200
    assert export.headers["x-export-approved"] == "false"
