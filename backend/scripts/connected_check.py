"""Connected Check: one script across the five tasks (BUILD_GUIDE Phase 7).

Starts a temporary uvicorn backend on port 8765 with its own temporary database, then
runs the five-step sequence over real HTTP and WebSocket connections.

Steps: 1 editing + isolation, 2 branches + comment, 3 review/merge + stale approval,
4 late AI reply + removal while offline, 5 crash recovery and invariants.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="clauseboard-check-"))
os.environ["DATABASE_PATH"] = str(TMP / "workspace.db")
os.environ["BLOB_DIR"] = str(TMP / "blobs")
os.environ["KEY_DIR"] = str(TMP / "keys")
os.environ["DEV_TOOLS"] = "1"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:3000"

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

import httpx  # noqa: E402
from sqlalchemy import text  # noqa: E402
from websockets.sync.client import connect  # noqa: E402

from app import cli  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db import connection as db  # noqa: E402

PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
WS_BASE = f"ws://127.0.0.1:{PORT}"
PASSWORDS = json.loads(
    (BACKEND_DIR.parent / "database" / "seed" / "demo_accounts.json").read_text(
        encoding="utf-8"
    )
)


def login(email: str) -> httpx.Client:
    client = httpx.Client(base_url=BASE, trust_env=False, timeout=30)
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORDS[email]}
    )
    assert response.status_code == 200, response.text
    return client


def btext(block: dict) -> str:
    return "".join(span["t"] for span in block["content"])


def ws_recv_until(ws, wanted: str, extra: str | None = None, limit: int = 30) -> dict:
    for _ in range(limit):
        message = json.loads(ws.recv(timeout=8))
        if message.get("type") == wanted and (extra is None or extra in json.dumps(message)):
            return message
    raise AssertionError(f"no {wanted} message")  # noqa: TRY003


def op_payload(op_id, base, block_id, text_value, op_type="update_block"):
    return {
        "op_id": op_id, "base_revision_id": base, "type": op_type,
        "block_id": block_id, "payload": {"text": text_value},
    }


def main() -> None:
    db.reset_engine()
    cli.reset()
    env = os.environ.copy()
    env["DEV_TOOLS"] = "1"
    env["DATABASE_PATH"] = str(TMP / "workspace.db")
    env["BLOB_DIR"] = str(TMP / "blobs")
    env["KEY_DIR"] = str(TMP / "keys")
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
        cwd=str(BACKEND_DIR), env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(80):
            try:
                if httpx.get(f"{BASE}/openapi.json", trust_env=False, timeout=1).status_code == 200:
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.25)
        else:
            raise RuntimeError("backend did not start")  # noqa: TRY003
        run_steps()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()


def run_steps() -> None:
    maya = login("maya@mehtarao.example")
    arjun = login("arjun@mehtarao.example")
    nisha = login("nisha@mehtarao.example")
    kabir = login("kabir@outside.example")
    leena = login("leena@iyermenon.example")

    print("Step 1: repository and editing")
    assert leena.get("/api/v1/cases/case-sahyadri").status_code == 404
    docs = arjun.get("/api/v1/cases/case-sahyadri/documents").json()["items"]
    doc_id = docs[0]["id"]
    detail = arjun.get(f"/api/v1/documents/{doc_id}").json()
    branch_main = detail["branch"]["id"]
    block = next(
        (b for b in detail["blocks"] if "3,000,000" in btext(b)),
        next(b for b in detail["blocks"] if b["type"] == "paragraph"),
    )
    block_id = block["id"]
    head = detail["head_revision_id"]
    cookie_a = arjun.cookies.get("cw_session")
    cookie_n = nisha.cookies.get("cw_session")
    ws_url = f"{WS_BASE}/ws/documents/{doc_id}/branches/{branch_main}"
    headers_a = {"Cookie": f"cw_session={cookie_a}", "Origin": "http://localhost:3000"}
    headers_n = {"Cookie": f"cw_session={cookie_n}", "Origin": "http://localhost:3000"}
    with connect(ws_url, additional_headers=headers_a) as ws_a, connect(
        ws_url, additional_headers=headers_n
    ) as ws_n:
        for ws in (ws_a, ws_n):
            ws.send(json.dumps({"type": "hello", "client_id": "check", "last_revision_id": head}))
        ws_recv_until(ws_a, "welcome")
        ws_recv_until(ws_n, "welcome")
        names: set[str] = set()
        for _ in range(12):
            message = json.loads(ws_a.recv(timeout=8))
            if message.get("type") == "presence":
                names = {entry["name"] for entry in message["presence"]}
                if len(names) >= 2:
                    break
        assert len(names) >= 2, names
        ws_a.send(
            json.dumps(
                {
                    **op_payload("check-ws-1", head, block_id, btext(block) + " Arjun"),
                    "client_id": "check",
                }
            )
        )
        remote = ws_recv_until(ws_n, "remote_op", "check-ws-1")
        ack = ws_recv_until(ws_a, "ack", "check-ws-1")
        assert ack["outcome"] == "applied"
        assert remote["op_id"] == "check-ws-1"
        rev_after_live = ack["revision_id"]
    print("  ok: live edit, presence, Leena gets 404")

    print("Step 2: separate drafts and a comment")
    def branch(client, name):
        response = client.post(
            f"/api/v1/documents/{doc_id}/branches",
            json={"name": name, "from_revision_id": rev_after_live},
        )
        assert response.status_code == 200, response.text
        return response.json()

    branch_a = branch(arjun, "arjun-check")
    branch_b = branch(nisha, "nisha-check")
    a_edit = arjun.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_a['id']}/ops",
        json=op_payload(
            "check-a-1", branch_a["head_revision_id"], block_id,
            btext(block) + " Arjun cap 4M",
        ),
    )
    assert a_edit.json()["outcome"] == "applied", a_edit.text
    b_edit = nisha.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_b['id']}/ops",
        json=op_payload(
            "check-b-1", branch_b["head_revision_id"], block_id,
            btext(block) + " Nisha cap 5M",
        ),
    )
    assert b_edit.json()["outcome"] == "applied", b_edit.text
    quote = "aggregate liability" if "aggregate liability" in btext(block) else btext(block)[:24]
    comment = kabir.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_a['id']}/comments",
        json={"anchor_block_id": block_id, "quote": quote, "body": "Reviewer check on clause 2."},
    )
    assert comment.status_code == 200, comment.text
    print("  ok: two branches with different edits and a reviewer comment")

    print("Step 3: review, merge, stale approval rejected, fresh approval merges")
    review = arjun.post(
        "/api/v1/reviews",
        json={
            "document_id": doc_id, "source_branch_id": branch_a["id"],
            "target_branch_id": branch_b["id"],
        },
    )
    assert review.status_code == 200, review.text
    review_id = review.json()["id"]

    def resolve_and_approve(after_preview: dict | None = None):
        current = maya.get(f"/api/v1/reviews/{review_id}").json()["preview"]
        preview = after_preview or current
        if preview["conflicts"]:
            resolutions = [
                {"block_id": c["block_id"], "choice": "ours", "reason": "Keep target wording."}
                for c in preview["conflicts"]
            ]
            resolved = arjun.post(
                f"/api/v1/reviews/{review_id}/resolutions",
                json={"preview_id": preview["id"], "resolutions": resolutions},
            )
            assert resolved.status_code == 200, resolved.text
            preview = resolved.json()
        approved = maya.post(
            f"/api/v1/reviews/{review_id}/approve", json={"preview_id": preview["id"]}
        )
        assert approved.status_code == 200, approved.text
        return preview

    first_preview = resolve_and_approve()
    assert first_preview["conflicts"] == []
    late = arjun.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_a['id']}/ops",
        json=op_payload(
            "check-a-2", a_edit.json()["revision_id"], block_id,
            btext(block) + " Arjun late edit",
        ),
    )
    assert late.json()["outcome"] == "applied", late.text
    rejected = maya.post(f"/api/v1/reviews/{review_id}/merge")
    assert rejected.status_code == 409, rejected.text
    rebuilt = arjun.post(f"/api/v1/reviews/{review_id}/preview")
    assert rebuilt.status_code == 200, rebuilt.text
    resolve_and_approve(rebuilt.json())
    merged = maya.post(f"/api/v1/reviews/{review_id}/merge")
    assert merged.status_code == 200, merged.text
    merged_rev = merged.json()["revision_id"]
    merged_detail = maya.get(f"/api/v1/revisions/{merged_rev}").json()
    assert merged_detail["kind"] == "merge" and len(merged_detail["parents"]) == 2
    print("  ok: stale approval rejected, new approval merged with two parents")

    print("Step 4: late AI reply rejected, removed user's offline edit not saved")
    held = maya.post("/api/v1/dev/ai/hold", json={"hold": True})
    assert held.status_code == 200, held.text
    ai_request = arjun.post(
        "/api/v1/ai/rewrite",
        json={
            "case_id": "case-sahyadri", "document_id": doc_id,
            "branch_id": branch_b["id"], "block_id": block_id,
            "start": 0, "end": 0, "instruction": "Tighten this clause.",
            "scenario": "NORMAL",
        },
    )
    assert ai_request.status_code == 200, ai_request.text
    request_id = ai_request.json()["id"]
    assert ai_request.json()["status"] == "running", ai_request.text
    changed = arjun.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_b['id']}/ops",
        json=op_payload(
            "check-b-2", merged_rev, block_id, btext(block) + " Nisha cap 5M edited"
        ),
    )
    assert changed.json()["outcome"] in ("applied", "merged"), changed.text
    released = maya.post(
        "/api/v1/dev/ai/release", json={"request_id": request_id, "duplicate": False}
    )
    assert released.status_code == 200, released.text
    assert released.json()["disposition"] == "discarded_stale_input", released.text
    ai_view = arjun.get(f"/api/v1/ai/requests/{request_id}").json()
    assert ai_view["status"] == "failed" and ai_view["error_code"] == "STALE_INPUT"
    maya.post("/api/v1/dev/ai/hold", json={"hold": False})

    removed = maya.delete("/api/v1/cases/case-sahyadri/members/user-nisha")
    assert removed.status_code == 200, removed.text
    offline = nisha.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_b['id']}/ops",
        json=op_payload("check-nisha-offline", merged_rev, block_id, "Typed while offline."),
    )
    assert offline.status_code == 404, offline.text
    with db.read() as conn:
        assert conn.execute(
            text("SELECT COUNT(*) FROM edit_ops WHERE op_id = 'check-nisha-offline'")
        ).scalar() == 0
        audit_count = conn.execute(
            text("SELECT COUNT(*) FROM audit_log WHERE action = 'edit_rejected_no_access'")
        ).scalar()
        assert int(audit_count) >= 1
    print("  ok: stale AI reply discarded, revoked offline edit rejected")

    print("Step 5: crash recovery and invariants")
    first_invariants = maya.get("/api/v1/dev/invariants").json()
    assert first_invariants["ok"] is True, first_invariants
    second = arjun.post(
        "/api/v1/reviews",
        json={
            "document_id": doc_id, "source_branch_id": branch_a["id"],
            "target_branch_id": branch_b["id"],
        },
    )
    assert second.status_code == 200, second.text
    review_id = second.json()["id"]
    build = arjun.post(f"/api/v1/reviews/{review_id}/preview")
    assert build.status_code == 200, build.text
    resolve_and_approve()
    script = (
        "import os\n"
        "from app.db import connection as db\n"
        "from app.services import merge\n"
        "with db.write_tx() as conn:\n"
        "    merge.execute_merge(conn, actor_id='user-maya', review_id=REVIEW)\n"
        "os._exit(0)\n"
    )
    env = os.environ.copy()
    env["DEV_TOOLS"] = "1"
    env["FAULT_INJECT"] = "merge_before_commit"
    env["DATABASE_PATH"] = str(get_settings().database_path)
    env["BLOB_DIR"] = str(get_settings().blob_dir)
    env["KEY_DIR"] = str(get_settings().key_dir)
    crashed = subprocess.run(
        [sys.executable, "-c", f"REVIEW = {review_id!r}\n" + script],
        cwd=str(BACKEND_DIR), env=env, capture_output=True, text=True, timeout=60,
    )
    assert crashed.returncode == 1, crashed.stderr
    state = maya.get(f"/api/v1/reviews/{review_id}").json()
    assert state["state"] == "Approved" and state["merged_revision_id"] is None, state
    with db.read() as conn:
        records = conn.execute(
            text("SELECT COUNT(*) FROM merge_records WHERE review_id = :r"), {"r": review_id}
        ).scalar()
        assert int(records) == 0
        comments = conn.execute(text("SELECT COUNT(*) FROM comments")).scalar()
        assert int(comments) >= 1
    after_crash = maya.get("/api/v1/dev/invariants").json()
    assert after_crash["ok"] is True, after_crash
    final_merge = maya.post(f"/api/v1/reviews/{review_id}/merge")
    assert final_merge.status_code == 200, final_merge.text
    final_invariants = maya.get("/api/v1/dev/invariants").json()
    assert final_invariants["ok"] is True, final_invariants
    print("  ok: crash mid-merge left nothing; restart merged cleanly; invariants hold")
    print("Connected Check passed: all 5 steps.")


if __name__ == "__main__":
    main()
