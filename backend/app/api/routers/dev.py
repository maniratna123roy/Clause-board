"""Dev routes: present only when DEV_TOOLS=1, otherwise a uniform 404."""

import json
import uuid

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text

from app.api.schemas.ai import HoldBody, ReleaseBody
from app.api.schemas.reviews import InvariantsResponse
from app.core.config import REPO_ROOT, get_settings
from app.core.errors import NotFound
from app.db import connection as db
from app.realtime.hub import hub
from app.security.permissions import display_firm_role
from app.services import ai as ai_service
from app.services import edits as edits_service
from app.services import files as files_service
from app.services import merge as merge_service
from app.services import references as references_service
from app.services import revisions
from app.services.docx_io import block_text

router = APIRouter(prefix="/dev", tags=["dev"])
_SEED_DIR = REPO_ROOT / "database" / "seed"


def _load(name: str) -> dict:
    return json.loads((_SEED_DIR / name).read_text(encoding="utf-8"))


def _require_dev_tools() -> None:
    if not get_settings().dev_tools:
        raise NotFound()


class FaultBody(BaseModel):
    name: str


class SimulateConflictBody(BaseModel):
    document_id: str
    branch_id: str
    block_id: str | None = None
    user_email: str | None = None


@router.get("/demo-accounts", operation_id="demo_accounts")
def demo_accounts() -> dict:
    _require_dev_tools()
    seed = _load("sample_data/seed_data.json")
    passwords = _load("demo_accounts.json")
    case_names = {case["id"]: case["name"] for case in seed["cases"]}
    firm_names = {firm["id"]: firm["name"] for firm in seed["firms"]}
    items = []
    for user in seed["users"]:
        items.append(
            {
                "name": user["name"],
                "email": user["email"],
                "password": passwords.get(user["email"], ""),
                "role": display_firm_role(user["firm_role"]),
                "firm": firm_names[user["firm_id"]],
                "cases": [
                    case_names[case["id"]]
                    for case in seed["cases"]
                    if any(member["user_id"] == user["id"] for member in case["members"])
                ],
            }
        )
    return {"items": items}


@router.post("/reset", operation_id="dev_reset")
def dev_reset() -> dict:
    _require_dev_tools()
    from app import cli

    ai_service.clear_held()
    db.reset_engine()
    cli.reset()
    return {"ok": True}


@router.post("/import-replacement", operation_id="dev_import_replacement")
def dev_import_replacement() -> dict:
    """Imports the held-back later agreement through the real replace-source path."""
    _require_dev_tools()
    sources_dir = _SEED_DIR / "sample_data" / "sources"
    data = (sources_dir / "07_acquisition_agreement_v2.docx").read_bytes()
    seed = _load("sample_data/seed_data.json")
    actor = seed["cases"][1]["created_by"]
    case_id = seed["cases"][1]["id"]
    with db.write_tx() as conn:
        new_id = files_service.replace_source(
            conn, actor_id=actor, case_id=case_id,
            logical_source_id="SRC-AGREEMENT",
            filename="07_acquisition_agreement_v2.docx", data=data,
        )
        report = references_service.check_references_against(
            conn, user_id=actor, case_id=case_id, source_file_id=new_id
        )
    return {"file_id": new_id, "references": report["items"]}


@router.post("/fault", operation_id="dev_arm_fault")
def dev_arm_fault(body: FaultBody) -> dict:
    _require_dev_tools()
    if body.name not in ("merge_before_commit",):
        raise NotFound()
    db.arm_fault(body.name)
    return {"ok": True, "armed": body.name}


@router.get("/invariants", operation_id="dev_invariants")
def dev_invariants() -> InvariantsResponse:
    _require_dev_tools()
    with db.read() as conn:
        result = merge_service.check_invariants(conn)
    return InvariantsResponse(**result)


@router.post("/simulate-conflict", operation_id="dev_simulate_conflict")
def dev_simulate_conflict(body: SimulateConflictBody) -> dict:
    _require_dev_tools()
    with db.write_tx() as conn:
        context = revisions.branch_for_user(
            conn, _actor_for_branch(conn, body.document_id, body.branch_id),
            body.document_id, body.branch_id, "doc.read",
        )
        document = context["document"]
        head = context["branch"]["head_revision_id"]
        if head is None:
            raise NotFound()
        blocks = revisions.load_blocks(conn, head)
        block = next(
            (b for b in blocks if b["id"] == body.block_id), None
        ) or next((b for b in blocks if b["type"] == "paragraph"), None)
        if block is None:
            raise NotFound()
        block_id = block["id"]
        original_text = block_text(block)
        actor_id = _actor_for_branch(conn, body.document_id, body.branch_id)
        partner_id = _first_partner(conn, document["case_id"])
        new_blocks = [dict(b) for b in blocks]
        index = next(i for i, b in enumerate(new_blocks) if b["id"] == block_id)
        new_blocks[index] = {**block, "content": [{"t": original_text + " (current wording)"}]}
        server_revision = revisions.create_revision(
            conn, document_id=body.document_id, branch_id=body.branch_id,
            blocks=new_blocks, kind="autosave", author_id=partner_id or actor_id,
            note="Simulated edit", parents=[head],
        )
        revisions.cas_head(conn, body.branch_id, head, server_revision)
        user_row = conn.execute(
            text("SELECT id FROM users WHERE email = :e COLLATE NOCASE"),
            {"e": body.user_email or "nisha@mehtarao.example"},
        ).first()
        user_id = user_row[0] if user_row is not None else actor_id
        result = edits_service.apply_edit(
            conn=conn, user_id=user_id, document_id=body.document_id,
            branch_id=body.branch_id,
            op={
                "op_id": f"simulate-{uuid.uuid4().hex}",
                "base_revision_id": head,
                "type": "update_block",
                "block_id": block_id,
                "payload": {"content": [{"t": original_text + " (offline change)"}]},
            },
        )
        hub.publish(
            body.document_id, body.branch_id,
            {"type": "conflict", "conflict_id": result.get("conflict_id"),
             "block_id": block_id, "op_id": result.get("op_id")},
        )
    return {"conflict_id": result.get("conflict_id"), "document_id": body.document_id,
            "branch_id": body.branch_id, "block_id": block_id}


def _first_partner(conn, case_id: str) -> str | None:
    row = conn.execute(
        text(
            "SELECT user_id FROM case_memberships WHERE case_id = :c AND role = 'partner' "
            "AND status = 'active' LIMIT 1"
        ),
        {"c": case_id},
    ).first()
    return None if row is None else row[0]


def _actor_for_branch(conn, document_id: str, branch_id: str) -> str:
    row = conn.execute(
        text("SELECT case_id FROM documents WHERE id = :d"), {"d": document_id}
    ).first()
    if row is None:
        raise NotFound()
    branch = conn.execute(
        text("SELECT id FROM branches WHERE id = :b AND document_id = :d"),
        {"b": branch_id, "d": document_id},
    ).first()
    if branch is None:
        raise NotFound()
    partner = _first_partner(conn, row[0])
    if partner is None:
        raise NotFound()
    return partner


@router.post("/ai/release", operation_id="dev_ai_release")
def dev_ai_release(body: ReleaseBody) -> dict:
    _require_dev_tools()
    with db.write_tx() as conn:
        result = ai_service.release_reply(
            conn, body.request_id, duplicate=body.duplicate
        )
        row = conn.execute(
            text("SELECT document_id, branch_id FROM ai_requests WHERE id = :i"),
            {"i": body.request_id},
        ).first()
    if row is not None:
        hub.publish(
            row[0], row[1],
            {"type": "ai_progress", "request_id": body.request_id,
             "status": "released", "progress": result.get("disposition")},
        )
    return result


@router.post("/ai/hold", operation_id="dev_ai_hold")
def dev_ai_hold(body: HoldBody) -> dict:
    _require_dev_tools()
    ai_service.set_hold_all(body.hold)
    return {"ok": True, "hold": body.hold}
