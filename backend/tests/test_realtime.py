"""Phase 4 checks: WebSocket handshake, live edits, conflicts, retries, revocation."""

import json
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import text

from tests.conftest import docx_from_blocks, make_document, make_fresh_team

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _setup(slug: str, blocks=None):
    team = make_fresh_team(slug)
    blocks = blocks or ["First paragraph of the draft.", "Second paragraph of the draft."]
    created = make_document(
        team["partner"], team["case_id"], f"Socket {slug}", blocks,
        logical=f"SRC-{slug.upper()}",
    )
    detail = team["partner"].get(f"/api/v1/documents/{created['document_id']}").json()
    return team, created, detail


def _recv_type(ws, wanted: str, limit: int = 12) -> dict:
    for _ in range(limit):
        message = ws.receive_json()
        if message.get("type") == wanted:
            return message
    raise AssertionError(f"no {wanted} message received")


def _update(client, doc_id, branch_id, block_id, base_revision_id, op_id, text_value):
    return client.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": op_id,
            "base_revision_id": base_revision_id,
            "type": "update_block",
            "block_id": block_id,
            "payload": {"text": text_value},
        },
    )


def test_ws_handshake_live_edit_and_presence():
    team, created, detail = _setup("ws1")
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = detail["head_revision_id"]
    block_id = detail["blocks"][0]["id"]
    editor = team["editor"]
    with editor.websocket_connect(
        f"/ws/documents/{doc_id}/branches/{branch_id}"
    ) as ws:
        ws.send_json({"type": "hello", "client_id": "client-1", "last_revision_id": head})
        welcome = _recv_type(ws, "welcome")
        assert welcome["head_revision_id"] == head
        assert welcome["snapshot"]["blocks"]
        ws.send_json(
            {
                "type": "update_block",
                "op_id": "ws-op-1",
                "client_id": "client-1",
                "base_revision_id": head,
                "block_id": block_id,
                "payload": {"text": "Live edit from the socket."},
            }
        )
        ack = _recv_type(ws, "ack")
        assert ack["op_id"] == "ws-op-1"
        assert ack["outcome"] == "applied"
        assert ack["revision_id"]
        ws.send_json({"type": "presence", "cursor_block_id": block_id, "state": "typing"})
        presence = _recv_type(ws, "presence")
        assert any(p["user_id"] == team["editor_id"] for p in presence["presence"])
    after = team["partner"].get(f"/api/v1/documents/{doc_id}").json()
    assert after["blocks"][0]["content"][0]["t"] == "Live edit from the socket."
    assert after["head_revision_id"] == ack["revision_id"]


def test_ws_denied_non_member_and_origin():
    team, created, _detail = _setup("ws2")
    outsider_team = make_fresh_team("ws2out")
    outsider = outsider_team["partner"]
    doc_id, branch_id = created["document_id"], created["branch_id"]

    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect) as excinfo:
        with outsider.websocket_connect(f"/ws/documents/{doc_id}/branches/{branch_id}"):
            pass
    assert excinfo.value.code == 4403

    with pytest.raises(WebSocketDisconnect) as excinfo:
        with team["partner"].websocket_connect(
            f"/ws/documents/{doc_id}/branches/{branch_id}",
            headers={"origin": "http://evil.example"},
        ):
            pass
    assert excinfo.value.code == 4403


def test_offline_conflict_both_orders():
    for index, (first_key, second_key) in enumerate(
        (("partner", "editor"), ("editor", "partner"))
    ):
        team, created, detail = _setup(f"order{index}")
        doc_id, branch_id = created["document_id"], created["branch_id"]
        head = detail["head_revision_id"]
        block_id = detail["blocks"][0]["id"]
        first_client, second_client = team[first_key], team[second_key]
        first_text = f"First arrival {index} retains its wording."
        second_text = f"Second arrival {index} keeps its own wording."
        first = _update(
            first_client, doc_id, branch_id, block_id, head, f"order-{index}-a", first_text
        )
        assert first.json()["outcome"] == "applied"
        second = _update(
            second_client, doc_id, branch_id, block_id, head, f"order-{index}-b", second_text
        )
        body = second.json()
        assert body["outcome"] == "conflict", body
        conflicts = team["partner"].get(
            f"/api/v1/documents/{doc_id}/branches/{branch_id}/conflicts"
        ).json()["items"]
        row = next(c for c in conflicts if c["id"] == body["conflict_id"])
        assert row["server_text"] == first_text
        assert row["client_text"] == second_text
        assert "First paragraph of the draft." in row["base_text"]
        after = team["partner"].get(f"/api/v1/documents/{doc_id}").json()
        assert after["blocks"][0]["content"][0]["t"] == first_text
        assert after["head_revision_id"] == first.json()["revision_id"]


def test_third_user_different_block():
    team, created, detail = _setup(
        "third", ["Clause one about dates.", "Clause two about liability."]
    )
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = detail["head_revision_id"]
    block_one, block_two = detail["blocks"][0]["id"], detail["blocks"][1]["id"]
    first = _update(
        team["partner"], doc_id, branch_id, block_one, head, "third-a", "Clause one updated."
    )
    assert first.json()["outcome"] == "applied"
    second = _update(
        team["editor"], doc_id, branch_id, block_two, head, "third-b", "Clause two updated."
    )
    assert second.json()["outcome"] == "applied"
    after = team["partner"].get(f"/api/v1/documents/{doc_id}").json()
    texts = [b["content"][0]["t"] for b in after["blocks"]]
    assert texts == ["Clause one updated.", "Clause two updated."]
    conflicts = team["partner"].get(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/conflicts"
    ).json()["items"]
    assert conflicts == []


def _subprocess_op(script: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["DEV_TOOLS"] = "1"
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_retry_and_restart_applies_once():
    team, created, detail = _setup("retry")
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = detail["head_revision_id"]
    block_id = detail["blocks"][0]["id"]
    script = (
        "import os\n"
        "from app.db import connection as db\n"
        "from app.services import edits\n"
        "with db.write_tx() as conn:\n"
        "    edits.apply_edit(conn=conn, user_id=USER, document_id=DOC,\n"
        "                     branch_id=BRANCH, op=OP)\n"
        "os._exit(1)\n"
    )
    op = {
        "op_id": "retry-op-1", "base_revision_id": head, "type": "update_block",
        "block_id": block_id, "payload": {"text": "Committed before the crash."},
    }
    code = (
        f"USER = {team['editor_id']!r}\nDOC = {doc_id!r}\nBRANCH = {branch_id!r}\n"
        f"OP = {json.dumps(op)}\n" + script
    )
    crashed = _subprocess_op(code)
    assert crashed.returncode == 1, crashed.stderr
    after_crash = team["partner"].get(f"/api/v1/documents/{doc_id}").json()
    assert after_crash["blocks"][0]["content"][0]["t"] == "Committed before the crash."
    committed_revision = after_crash["head_revision_id"]
    revisions_before = len(
        team["partner"].get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    retry = _update(
        team["editor"], doc_id, branch_id, block_id, head, "retry-op-1",
        "Committed before the crash.",
    )
    assert retry.json()["outcome"] == "duplicate"
    assert retry.json()["revision_id"] == committed_revision
    revisions_after = len(
        team["partner"].get(f"/api/v1/documents/{doc_id}/revisions").json()["items"]
    )
    assert revisions_after == revisions_before
    from app.db import connection as db

    db.reset_engine()
    with db.read() as conn:
        op_count = conn.execute(
            text("SELECT COUNT(*) FROM edit_ops WHERE branch_id = :b AND op_id = 'retry-op-1'"),
            {"b": branch_id},
        ).scalar()
        assert int(op_count) == 1
        still = conn.execute(
            text("SELECT content_hash FROM revisions WHERE id = :r"),
            {"r": committed_revision},
        ).first()
        assert still is not None
    invariants = team["partner"].get("/api/v1/dev/invariants").json()
    assert invariants["ok"] is True


def test_revoked_offline_edit_not_saved():
    team, created, detail = _setup("revoked")
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = detail["head_revision_id"]
    block_id = detail["blocks"][0]["id"]
    editor = team["editor"]
    removed = team["partner"].delete(
        f"/api/v1/cases/{team['case_id']}/members/{team['editor_id']}"
    )
    assert removed.status_code == 200, removed.text
    denied = _update(
        editor, doc_id, branch_id, block_id, head, "revoked-op-1",
        "Typed while offline after removal.",
    )
    assert denied.status_code == 404
    after = team["partner"].get(f"/api/v1/documents/{doc_id}").json()
    assert after["head_revision_id"] == head
    assert after["blocks"][0]["content"][0]["t"] == "First paragraph of the draft."
    from app.db import connection as db

    with db.read() as conn:
        assert conn.execute(
            text("SELECT COUNT(*) FROM edit_ops WHERE op_id = 'revoked-op-1'")
        ).scalar() == 0
        audit = conn.execute(
            text("SELECT COUNT(*) FROM audit_log WHERE action = 'edit_rejected_no_access'")
        ).scalar()
        assert int(audit) >= 1
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect) as excinfo:
        with editor.websocket_connect(f"/ws/documents/{doc_id}/branches/{branch_id}"):
            pass
    assert excinfo.value.code == 4403
    from app.db import connection as db

    _ = (docx_from_blocks, head)
