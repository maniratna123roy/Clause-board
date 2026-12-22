"""AI suggestion lifecycle: allow-list payload, attempts, staleness, accept via edit."""

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy import text

from app.ai_providers.demo import DemoProvider
from app.ai_providers.external import ExternalProvider
from app.core.config import get_settings
from app.core.errors import AppError, Conflict, Forbidden, NotFound, Validation
from app.security.authorize import authorize
from app.services import audit as audit_service
from app.services import edits as edits_service
from app.services import revisions
from app.services.docx_io import block_text

SCENARIOS = {
    "NORMAL", "DELAYED_RESULT", "DUPLICATE_RESULT", "CANCELLED", "RETRY_OLD_REPLY",
    "ACCESS_REMOVED", "CONTEXT_REMOVED", "FAILED",
}

_HELD: dict[str, list[dict]] = {}
_HOLD_ALL = False


def _uid() -> str:
    return uuid.uuid4().hex


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%fZ")


def _text_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def set_hold_all(hold: bool) -> None:
    global _HOLD_ALL
    _HOLD_ALL = hold


def clear_held() -> None:
    _HELD.clear()
    set_hold_all(False)


def _provider():
    settings = get_settings()
    if settings.ai_provider == "external":
        return ExternalProvider()
    return DemoProvider()


def _request_row(conn, request_id: str) -> dict:
    row = conn.execute(
        text("SELECT * FROM ai_requests WHERE id = :i"), {"i": request_id}
    ).first()
    if row is None:
        raise NotFound()
    return dict(row._mapping)


def _set_status(conn, request_id: str, status: str, *, progress: str | None = None,
                outcome: str | None = None, error_code: str | None = None) -> None:
    conn.execute(
        text(
            "UPDATE ai_requests SET status = :s, progress = COALESCE(:p, progress), "
            "outcome = COALESCE(:o, outcome), error_code = :e, updated_at = :now "
            "WHERE id = :i"
        ),
        {
            "s": status, "p": progress, "o": outcome, "e": error_code, "now": _now(),
            "i": request_id,
        },
    )


def _record_reply(conn, *, reply_id: str, request: dict, attempt_id: str | None,
                  attempt_uuid: str | None, body: str | None, disposition: str) -> None:
    conn.execute(
        text(
            "INSERT INTO ai_replies (id, reply_id, request_id, attempt_id, attempt_uuid, "
            "body, disposition) VALUES (:i, :rid, :req, :aid, :au, :body, :disp)"
        ),
        {
            "i": _uid(), "rid": reply_id, "req": request["id"], "aid": attempt_id,
            "au": attempt_uuid, "body": body, "disp": disposition,
        },
    )


def _fail(conn, request: dict, code: str) -> None:
    _set_status(conn, request["id"], "failed", progress="Failed", error_code=code)
    conn.execute(
        text("UPDATE ai_attempts SET status = 'failed' WHERE id = :a"),
        {"a": request["current_attempt_id"]},
    )
    audit_service.record(
        conn, actor_id=request["user_id"], case_id=request["case_id"],
        action="ai.failed", object_type="ai_request", object_id=request["id"],
        meta={"code": code},
    )


def create_request(
    conn, *, actor_id: str, case_id: str, document_id: str, branch_id: str,
    block_id: str, start: int, end: int, instruction: str, context_item_ids: list[str],
    scenario: str = "NORMAL",
) -> str:
    authorize(conn, actor_id, case_id, "ai.request")
    context = revisions.branch_for_user(conn, actor_id, document_id, branch_id, "doc.read")
    if context["document"]["case_id"] != case_id:
        raise NotFound()
    if scenario not in SCENARIOS:
        scenario = "NORMAL"
    head = context["branch"]["head_revision_id"]
    if head is None:
        raise Validation("This branch has no saved version yet.")
    blocks = revisions.load_blocks(conn, head)
    block = next((b for b in blocks if b["id"] == block_id), None)
    if block is None:
        raise NotFound()
    full_text = block_text(block)
    if end <= start:
        start, end = 0, len(full_text)
    start = max(0, min(start, len(full_text)))
    end = max(start, min(end, len(full_text)))
    selected = full_text[start:end]
    if not selected.strip():
        raise Validation("Select the text you want the suggestion to rewrite.")
    refs = []
    for item_id in context_item_ids:
        row = conn.execute(
            text(
                "SELECT id, version FROM case_context_items "
                "WHERE id = :i AND case_id = :c AND deleted_at IS NULL"
            ),
            {"i": item_id, "c": case_id},
        ).first()
        if row is None:
            raise Validation("Choose context items from this case only.")
        refs.append({"item_id": row[0], "version": int(row[1])})
    selection = {
        "block_id": block_id, "start": start, "end": end, "text": selected,
        "block_text_hash": _text_hash(full_text),
    }
    request_id = _uid()
    conn.execute(
        text(
            "INSERT INTO ai_requests (id, case_id, document_id, branch_id, user_id, "
            "input_revision_id, selection_json, instruction, context_refs_json, "
            "status, scenario, progress) VALUES (:i, :c, :d, :b, :u, :rev, :sel, :ins, "
            ":refs, 'queued', :sc, 'Queued')"
        ),
        {
            "i": request_id, "c": case_id, "d": document_id, "b": branch_id,
            "u": actor_id, "rev": head, "sel": json.dumps(selection),
            "ins": instruction.strip()[:2000], "refs": json.dumps(refs), "sc": scenario,
        },
    )
    attempt_id = _uid()
    attempt_uuid = _uid()
    conn.execute(
        text(
            "INSERT INTO ai_attempts (id, request_id, attempt_no, attempt_uuid) "
            "VALUES (:i, :r, 1, :au)"
        ),
        {"i": attempt_id, "r": request_id, "au": attempt_uuid},
    )
    conn.execute(
        text("UPDATE ai_requests SET current_attempt_id = :a WHERE id = :i"),
        {"a": attempt_id, "i": request_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="ai.request",
        object_type="ai_request", object_id=request_id,
        meta={"scenario": scenario, "selection_hash": selection["block_text_hash"]},
    )
    return request_id


def process_request(conn, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    if request["status"] not in ("queued", "running"):
        return request
    attempt = conn.execute(
        text("SELECT * FROM ai_attempts WHERE id = :a"),
        {"a": request["current_attempt_id"]},
    ).first()
    if attempt is None:
        raise NotFound()
    attempt = dict(attempt._mapping)
    _set_status(conn, request_id, "running", progress="Running")
    selection = json.loads(request["selection_json"])
    scenario = request["scenario"] or "NORMAL"
    try:
        body = _provider().propose(selection["text"], request["instruction"], scenario)
    except Exception:  # noqa: BLE001 - provider failures become a visible failed state
        _fail(conn, request, "PROVIDER_FAILED")
        return _request_row(conn, request_id)
    reply_id = f"reply-{_uid()}"
    pending = {"attempt_uuid": attempt["attempt_uuid"], "attempt_id": attempt["id"],
               "reply_id": reply_id, "body": body}
    if scenario != "NORMAL" or _HOLD_ALL:
        _HELD.setdefault(request_id, []).append(pending)
        return _request_row(conn, request_id)
    deliver_reply(
        conn, request_id=request_id, attempt_uuid=pending["attempt_uuid"],
        reply_id=reply_id, body=body,
    )
    return _request_row(conn, request_id)


def deliver_reply(conn, *, request_id: str, attempt_uuid: str, reply_id: str,
                  body: str) -> dict:
    request = _request_row(conn, request_id)
    if conn.execute(
        text("SELECT 1 FROM ai_replies WHERE reply_id = :r"), {"r": reply_id}
    ).first():
        return {"disposition": "duplicate_ignored", "request_id": request_id}
    attempt_row = conn.execute(
        text("SELECT * FROM ai_attempts WHERE attempt_uuid = :a"),
        {"a": attempt_uuid},
    ).first()
    attempt_id = dict(attempt_row._mapping)["id"] if attempt_row is not None else None
    if attempt_id is None or request["current_attempt_id"] != attempt_id:
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body,
                      disposition="discarded_old_attempt")
        return {"disposition": "discarded_old_attempt", "request_id": request_id}
    if request["status"] in ("cancelled", "completed"):
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body, disposition="discarded_cancelled")
        return {"disposition": "discarded_cancelled", "request_id": request_id}
    if request["status"] == "failed":
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body, disposition="discarded_failed")
        return {"disposition": "discarded_failed", "request_id": request_id}
    try:
        authorize(conn, request["user_id"], request["case_id"], "ai.request")
    except (AppError, Forbidden):
        _fail(conn, request, "ACCESS_REMOVED")
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body,
                      disposition="discarded_access_removed")
        return {"disposition": "discarded_access_removed", "request_id": request_id}
    if _context_changed(conn, request):
        _fail(conn, request, "CONTEXT_CHANGED")
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body,
                      disposition="discarded_context_changed")
        return {"disposition": "discarded_context_changed", "request_id": request_id}
    if _input_stale(conn, request):
        _fail(conn, request, "STALE_INPUT")
        _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                      attempt_uuid=attempt_uuid, body=body,
                      disposition="discarded_stale_input")
        return {"disposition": "discarded_stale_input", "request_id": request_id}
    _record_reply(conn, reply_id=reply_id, request=request, attempt_id=attempt_id,
                  attempt_uuid=attempt_uuid, body=body, disposition="proposal")
    _set_status(conn, request_id, "waiting_for_review", progress="Ready to review")
    conn.execute(
        text("UPDATE ai_attempts SET status = 'replied' WHERE id = :a"),
        {"a": attempt_id},
    )
    audit_service.record(
        conn, actor_id=request["user_id"], case_id=request["case_id"],
        action="ai.proposal", object_type="ai_request", object_id=request_id,
        meta={"reply_hash": _text_hash(body)},
    )
    return {"disposition": "proposal", "request_id": request_id, "reply_id": reply_id}


def _context_changed(conn, request: dict) -> bool:
    refs = json.loads(request["context_refs_json"])
    for ref in refs:
        row = conn.execute(
            text("SELECT version, deleted_at FROM case_context_items WHERE id = :i"),
            {"i": ref["item_id"]},
        ).first()
        if row is None or row[1] is not None or int(row[0]) != int(ref["version"]):
            return True
    return False


def _current_block(conn, request: dict) -> dict | None:
    branch = conn.execute(
        text("SELECT head_revision_id FROM branches WHERE id = :b"),
        {"b": request["branch_id"]},
    ).first()
    if branch is None or branch[0] is None:
        return None
    blocks = revisions.load_blocks(conn, branch[0])
    selection = json.loads(request["selection_json"])
    return next((b for b in blocks if b["id"] == selection["block_id"]), None)


def _input_stale(conn, request: dict) -> bool:
    block = _current_block(conn, request)
    if block is None:
        return True
    selection = json.loads(request["selection_json"])
    return _text_hash(block_text(block)) != selection["block_text_hash"]


def release_reply(conn, request_id: str, duplicate: bool = False) -> dict:
    pending = _HELD.get(request_id)
    if not pending:
        raise Validation("No held AI reply for this request.")
    entry = pending.pop(0)
    if not pending:
        _HELD.pop(request_id, None)
    result = deliver_reply(
        conn, request_id=request_id, attempt_uuid=entry["attempt_uuid"],
        reply_id=entry["reply_id"], body=entry["body"],
    )
    if duplicate:
        second = deliver_reply(
            conn, request_id=request_id, attempt_uuid=entry["attempt_uuid"],
            reply_id=entry["reply_id"], body=entry["body"],
        )
        result["duplicate"] = second
    return result


def accept_proposal(conn, *, actor_id: str, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    if request["status"] == "completed" and request["outcome"] == "accepted":
        if request["result_revision_id"]:
            return {"request_id": request_id, "revision_id": request["result_revision_id"],
                    "already_accepted": True}
    if request["status"] != "waiting_for_review":
        raise Conflict("This suggestion is not waiting for a decision.")
    reply = conn.execute(
        text(
            "SELECT * FROM ai_replies WHERE request_id = :r AND disposition = 'proposal' "
            "ORDER BY created_at DESC LIMIT 1"
        ),
        {"r": request_id},
    ).first()
    if reply is None:
        raise Conflict("There is no suggestion to accept.")
    reply = dict(reply._mapping)
    if _context_changed(conn, request):
        raise Conflict(
            "The case context changed after you asked, so nothing was applied. "
            "Run it again on the current text."
        )
    selection = json.loads(request["selection_json"])
    block = _current_block(conn, request)
    if block is None or _text_hash(block_text(block)) != selection["block_text_hash"]:
        raise Conflict(
            "The text changed after you asked, so nothing was applied. "
            "Run it again on the current text."
        )
    current_text = block_text(block)
    start, end = int(selection["start"]), int(selection["end"])
    if 0 <= start < end <= len(current_text):
        new_text = current_text[:start] + reply["body"] + current_text[end:]
    else:
        new_text = reply["body"]
    op = {
        "op_id": f"ai-accept-{request_id}",
        "base_revision_id": request["input_revision_id"],
        "type": "update_block",
        "block_id": selection["block_id"],
        "payload": {"content": [{"t": new_text}]},
        "kind": "ai",
    }
    try:
        result = edits_service.apply_edit(
            conn=conn, user_id=actor_id, document_id=request["document_id"],
            branch_id=request["branch_id"], op=op,
        )
    except Forbidden:
        raise
    if result["outcome"] == "conflict" or not result["revision_id"]:
        raise Conflict("This suggestion conflicts with a newer change.")
    conn.execute(
        text("UPDATE ai_replies SET disposition = 'accepted' WHERE id = :i"),
        {"i": reply["id"]},
    )
    conn.execute(
        text(
            "UPDATE ai_requests SET status = 'completed', outcome = 'accepted', "
            "result_revision_id = :rev, progress = 'Applied', updated_at = :now "
            "WHERE id = :i"
        ),
        {"rev": result["revision_id"], "now": _now(), "i": request_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=request["case_id"], action="ai.accept",
        object_type="ai_request", object_id=request_id,
        revision_id=result["revision_id"],
    )
    return {"request_id": request_id, "revision_id": result["revision_id"],
            "outcome": result["outcome"]}


def reject_proposal(conn, *, actor_id: str, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    if request["status"] != "waiting_for_review":
        raise Conflict("This suggestion is not waiting for a decision.")
    conn.execute(
        text(
            "UPDATE ai_replies SET disposition = 'rejected' "
            "WHERE request_id = :r AND disposition = 'proposal'"
        ),
        {"r": request_id},
    )
    _set_status(conn, request_id, "completed", progress="Rejected", outcome="rejected")
    audit_service.record(
        conn, actor_id=actor_id, case_id=request["case_id"], action="ai.reject",
        object_type="ai_request", object_id=request_id,
    )
    return {"request_id": request_id}


def cancel_request(conn, *, actor_id: str, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    if request["status"] == "cancelled":
        return {"request_id": request_id}
    if request["status"] not in ("queued", "running", "waiting_for_review"):
        raise Conflict("This suggestion has already finished.")
    conn.execute(
        text(
            "UPDATE ai_replies SET disposition = 'cancelled' "
            "WHERE request_id = :r AND disposition = 'proposal'"
        ),
        {"r": request_id},
    )
    _set_status(conn, request_id, "cancelled", progress="Cancelled", outcome="cancelled")
    conn.execute(
        text("UPDATE ai_attempts SET status = 'cancelled' WHERE id = :a"),
        {"a": request["current_attempt_id"]},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=request["case_id"], action="ai.cancel",
        object_type="ai_request", object_id=request_id,
    )
    return {"request_id": request_id}


def retry_request(conn, *, actor_id: str, request_id: str) -> str:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    if request["status"] not in ("failed", "cancelled"):
        raise Conflict("Only a failed or cancelled suggestion can run again.")
    attempt_no = int(
        conn.execute(
            text("SELECT COALESCE(MAX(attempt_no), 0) FROM ai_attempts WHERE request_id = :r"),
            {"r": request_id},
        ).scalar()
    ) + 1
    attempt_id = _uid()
    conn.execute(
        text(
            "INSERT INTO ai_attempts (id, request_id, attempt_no, attempt_uuid) "
            "VALUES (:i, :r, :n, :au)"
        ),
        {"i": attempt_id, "r": request_id, "n": attempt_no, "au": _uid()},
    )
    conn.execute(
        text(
            "UPDATE ai_requests SET status = 'queued', error_code = NULL, outcome = NULL, "
            "current_attempt_id = :a, progress = 'Queued', updated_at = :now WHERE id = :i"
        ),
        {"a": attempt_id, "now": _now(), "i": request_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=request["case_id"], action="ai.retry",
        object_type="ai_request", object_id=request_id, meta={"attempt": attempt_no},
    )
    return request_id


def undo_proposal(conn, *, actor_id: str, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    if request["outcome"] != "accepted" or not request["result_revision_id"]:
        raise Conflict("There is no applied suggestion to undo.")
    selection = json.loads(request["selection_json"])
    block_id = selection["block_id"]
    accepted_block = next(
        (b for b in revisions.load_blocks(conn, request["result_revision_id"])
         if b["id"] == block_id), None
    )
    if accepted_block is None:
        raise Conflict("This paragraph changed after the suggestion was applied.")
    current_block = _current_block(conn, request)
    if current_block is None or block_text(current_block) != block_text(accepted_block):
        raise Conflict(
            "This paragraph changed after the suggestion was applied, so it can't be "
            "undone automatically. Edit it by hand instead."
        )
    old_block = next(
        (b for b in revisions.load_blocks(conn, request["input_revision_id"])
         if b["id"] == block_id), None
    )
    old_text = block_text(old_block) if old_block is not None else selection["text"]
    head = revisions.head_revision(conn, request["branch_id"])
    op = {
        "op_id": f"ai-undo-{request_id}",
        "base_revision_id": head,
        "type": "update_block",
        "block_id": block_id,
        "payload": {"content": [{"t": old_text}]},
        "kind": "ai",
    }
    result = edits_service.apply_edit(
        conn=conn, user_id=actor_id, document_id=request["document_id"],
        branch_id=request["branch_id"], op=op,
    )
    conn.execute(
        text(
            "UPDATE ai_requests SET outcome = 'undone', result_revision_id = :rev, "
            "progress = 'Undone', updated_at = :now WHERE id = :i"
        ),
        {"rev": result["revision_id"] or request["result_revision_id"], "now": _now(),
         "i": request_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=request["case_id"], action="ai.undo",
        object_type="ai_request", object_id=request_id,
        revision_id=result["revision_id"],
    )
    return {"request_id": request_id, "revision_id": result["revision_id"]}


def add_feedback(conn, *, actor_id: str, request_id: str, rating: str, note: str | None) -> None:
    request = _request_row(conn, request_id)
    authorize(conn, actor_id, request["case_id"], "ai.request")
    conn.execute(
        text(
            "INSERT INTO ai_feedback (id, request_id, user_id, rating, note) "
            "VALUES (:i, :r, :u, :rating, :note)"
        ),
        {"i": _uid(), "r": request_id, "u": actor_id, "rating": rating, "note": note},
    )


def request_view(conn, user_id: str, request_id: str) -> dict:
    request = _request_row(conn, request_id)
    authorize(conn, user_id, request["case_id"], "case.view")
    return _view(conn, request)


def _view(conn, request: dict) -> dict:
    reply = conn.execute(
        text(
            "SELECT reply_id, body, disposition, created_at FROM ai_replies "
            "WHERE request_id = :r AND body IS NOT NULL "
            "ORDER BY CASE disposition WHEN 'proposal' THEN 0 WHEN 'accepted' THEN 1 "
            "ELSE 2 END, created_at DESC LIMIT 1"
        ),
        {"r": request["id"]},
    ).first()
    return {
        "id": request["id"], "case_id": request["case_id"],
        "document_id": request["document_id"], "branch_id": request["branch_id"],
        "user_id": request["user_id"], "status": request["status"],
        "outcome": request["outcome"], "error_code": request["error_code"],
        "progress": request["progress"], "scenario": request["scenario"],
        "selection": json.loads(request["selection_json"]),
        "instruction": request["instruction"],
        "context_refs": json.loads(request["context_refs_json"]),
        "current_attempt_id": request["current_attempt_id"],
        "result_revision_id": request["result_revision_id"],
        "created_at": request["created_at"], "updated_at": request["updated_at"],
        "reply": (
            {"reply_id": reply[0], "body": reply[1], "disposition": reply[2],
             "created_at": reply[3]}
            if reply else None
        ),
    }


def list_requests(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT * FROM ai_requests WHERE case_id = :c ORDER BY created_at DESC"
        ),
        {"c": case_id},
    ).fetchall()
    return [_view(conn, dict(row._mapping)) for row in rows]


# ---------- case context ----------

def _context_view(row) -> dict:
    data = dict(row._mapping)
    return {
        "id": data["id"], "case_id": data["case_id"], "body": data["body"],
        "source_file_id": data["source_file_id"],
        "source_filename": data.get("source_filename"),
        "source_block_id": data["source_block_id"], "version": int(data["version"]),
        "created_by_name": data.get("created_by_name"),
        "created_at": data["created_at"], "updated_at": data["updated_at"],
    }


def list_context(conn, user_id: str, case_id: str) -> list[dict]:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT cci.*, sf.filename AS source_filename, u.name AS created_by_name "
            "FROM case_context_items cci "
            "LEFT JOIN source_files sf ON sf.id = cci.source_file_id "
            "LEFT JOIN users u ON u.id = cci.created_by "
            "WHERE cci.case_id = :c AND cci.deleted_at IS NULL ORDER BY cci.created_at"
        ),
        {"c": case_id},
    ).fetchall()
    return [_context_view(row) for row in rows]


def create_context(conn, *, actor_id: str, case_id: str, body: str,
                   source_file_id: str | None = None,
                   source_block_id: str | None = None) -> dict:
    authorize(conn, actor_id, case_id, "context.manage")
    if source_file_id:
        file_row = conn.execute(
            text("SELECT id FROM source_files WHERE id = :f AND case_id = :c"),
            {"f": source_file_id, "c": case_id},
        ).first()
        if file_row is None:
            raise Validation("Choose a source file from this case.")
    item_id = _uid()
    conn.execute(
        text(
            "INSERT INTO case_context_items (id, case_id, body, source_file_id, "
            "source_block_id, created_by) VALUES (:i, :c, :b, :f, :s, :u)"
        ),
        {
            "i": item_id, "c": case_id, "b": body.strip()[:4000],
            "f": source_file_id, "s": source_block_id, "u": actor_id,
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="context.create",
        object_type="context_item", object_id=item_id,
    )
    row = conn.execute(
        text(
            "SELECT cci.*, sf.filename AS source_filename, u.name AS created_by_name "
            "FROM case_context_items cci "
            "LEFT JOIN source_files sf ON sf.id = cci.source_file_id "
            "LEFT JOIN users u ON u.id = cci.created_by WHERE cci.id = :i"
        ),
        {"i": item_id},
    ).first()
    return _context_view(row)


def update_context(conn, *, actor_id: str, context_id: str, body: str) -> dict:
    row = conn.execute(
        text("SELECT * FROM case_context_items WHERE id = :i"), {"i": context_id}
    ).first()
    if row is None or row.deleted_at is not None:
        raise NotFound()
    authorize(conn, actor_id, row.case_id, "context.manage")
    conn.execute(
        text(
            "UPDATE case_context_items SET body = :b, version = version + 1, "
            "updated_at = :now WHERE id = :i"
        ),
        {"b": body.strip()[:4000], "now": _now(), "i": context_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=row.case_id, action="context.update",
        object_type="context_item", object_id=context_id,
    )
    updated = conn.execute(
        text(
            "SELECT cci.*, sf.filename AS source_filename, u.name AS created_by_name "
            "FROM case_context_items cci "
            "LEFT JOIN source_files sf ON sf.id = cci.source_file_id "
            "LEFT JOIN users u ON u.id = cci.created_by WHERE cci.id = :i"
        ),
        {"i": context_id},
    ).first()
    return _context_view(updated)


def delete_context(conn, *, actor_id: str, context_id: str) -> None:
    row = conn.execute(
        text("SELECT * FROM case_context_items WHERE id = :i"), {"i": context_id}
    ).first()
    if row is None or row.deleted_at is not None:
        raise NotFound()
    authorize(conn, actor_id, row.case_id, "context.manage")
    conn.execute(
        text(
            "UPDATE case_context_items SET deleted_at = :now, version = version + 1, "
            "updated_at = :now WHERE id = :i"
        ),
        {"now": _now(), "i": context_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=row.case_id, action="context.delete",
        object_type="context_item", object_id=context_id,
    )


def fail_running_on_startup(conn) -> None:
    conn.execute(
        text(
            "UPDATE ai_requests SET status = 'failed', error_code = 'SERVER_RESTART', "
            "progress = 'Failed', updated_at = :now WHERE status = 'running'"
        ),
        {"now": _now()},
    )
    conn.execute(
        text("UPDATE ai_attempts SET status = 'failed' WHERE status = 'running'")
    )
