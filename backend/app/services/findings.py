"""Findings review table: one row per value per provenance; corrections are not approvals."""

import re
import uuid

from sqlalchemy import text

from app.core.config import get_settings
from app.core.errors import NotFound, Validation
from app.security.authorize import authorize
from app.services import audit as audit_service

FIELD_LABELS = {
    "effective_date": "Effective date",
    "liability_cap": "Liability cap",
    "notice_period_days": "Notice period",
}
FIELD_ORDER = list(FIELD_LABELS)


def _uid() -> str:
    return uuid.uuid4().hex


def status_for_field(conn, case_id: str, field_key: str) -> str:
    rows = conn.execute(
        text(
            "SELECT kind, value_norm FROM findings WHERE case_id = :c AND field_key = :k"
        ),
        {"c": case_id, "k": field_key},
    ).fetchall()
    if not rows:
        return "No value"
    known = {
        row[1] for row in rows
        if row[0] != "unknown" and row[1] and row[1] != "unknown"
    }
    if len(known) >= 2:
        return "Different values"
    if len(known) == 1:
        return "Single source"
    return "Unknown"


def _source_label(data: dict) -> str:
    source_id = data["source_file_id"]
    if not source_id:
        return ""
    blob_path = data["blob_path"]
    if not blob_path:
        return "Source unavailable"
    if not (get_settings().blob_dir / blob_path).exists():
        return "Source unavailable"
    if data["source_status"] == "superseded":
        return "Older version"
    return "Current"


def _row_view(row) -> dict:
    data = dict(row._mapping)
    origin = data["origin"]
    if origin == "lawyer_correction":
        provenance = (
            f"Lawyer correction by {data['author_name'] or 'a lawyer'}. "
            "Not partner approval."
        )
    elif origin == "demo_ai":
        provenance = "Demo suggestion"
    else:
        provenance = "Document"
    approval = (
        f"Confirmed by {data['confirmed_by_name']}"
        if data["confirmed_by_name"] else "Not approved"
    )
    return {
        "id": data["id"], "field_key": data["field_key"], "origin": origin,
        "provenance": provenance, "kind": data["kind"],
        "value_raw": data["value_raw"], "value_norm": data["value_norm"],
        "source_file_id": data["source_file_id"],
        "source_filename": data["source_filename"],
        "source_revision": data["source_revision"],
        "source_version": _source_label(data),
        "source_block_id": data["source_block_id"], "quote": data["quote"],
        "quote_start": data["quote_start"], "quote_end": data["quote_end"],
        "author_name": data["author_name"], "reason": data["reason"],
        "approval": approval, "confirmed": data["confirmed_by_name"] is not None,
        "created_at": data["created_at"],
    }


def list_findings(conn, user_id: str, case_id: str) -> dict:
    authorize(conn, user_id, case_id, "case.view")
    rows = conn.execute(
        text(
            "SELECT f.*, sf.filename AS source_filename, sf.source_revision, "
            "sf.status AS source_status, sf.blob_path, "
            "u.name AS author_name, cu.name AS confirmed_by_name "
            "FROM findings f "
            "LEFT JOIN source_files sf ON sf.id = f.source_file_id "
            "LEFT JOIN users u ON u.id = f.author_id "
            "LEFT JOIN users cu ON cu.id = f.confirmed_by "
            "WHERE f.case_id = :c ORDER BY f.created_at, f.id"
        ),
        {"c": case_id},
    ).fetchall()
    grouped: dict[str, list[dict]] = {key: [] for key in FIELD_ORDER}
    for row in rows:
        grouped.setdefault(row.field_key, []).append(_row_view(row))
    fields = []
    for key in FIELD_ORDER + [k for k in grouped if k not in FIELD_ORDER]:
        items = grouped.get(key, [])
        fields.append(
            {
                "field_key": key, "label": FIELD_LABELS.get(key, key.replace("_", " ")),
                "status": status_for_field(conn, case_id, key), "rows": items,
            }
        )
    return {"fields": fields}


def _case_of_finding(conn, finding_id: str) -> dict:
    row = conn.execute(
        text("SELECT * FROM findings WHERE id = :i"), {"i": finding_id}
    ).first()
    if row is None:
        raise NotFound()
    return dict(row._mapping)


def _normalise(field_key: str, value_raw: str) -> tuple[str, str]:
    raw = value_raw.strip()
    if field_key == "liability_cap":
        digits = re.sub(r"[^\d]", "", raw)
        if not digits:
            raise Validation("Enter the amount, for example 4,000,000.")
        return "amount", str(int(digits))
    if field_key == "notice_period_days":
        match = re.search(r"\d+", raw)
        if match:
            return "days", str(int(match.group(0)))
        return "unknown", "unknown"
    if field_key == "effective_date":
        from app.services.extraction import DATE_RE, MONTHS

        match = DATE_RE.search(raw)
        if match:
            day = int(match.group(1))
            month = MONTHS[match.group(2).lower()]
            year = int(match.group(3))
            return "date", f"{year:04d}-{month:02d}-{day:02d}"
        return "date", raw.lower()
    return "unknown", raw.lower()


def add_correction(conn, *, actor_id: str, finding_id: str, value_raw: str,
                   reason: str, field_key: str | None = None) -> str:
    original = _case_of_finding(conn, finding_id)
    case_id = original["case_id"]
    authorize(conn, actor_id, case_id, "doc.edit")
    key = field_key or original["field_key"]
    if not (reason or "").strip():
        raise Validation("Give a short reason for this correction.")
    kind, value_norm = _normalise(key, value_raw)
    correction_id = _uid()
    conn.execute(
        text(
            "INSERT INTO findings (id, case_id, field_key, origin, kind, value_raw, "
            "value_norm, author_id, reason) VALUES (:i, :c, :k, 'lawyer_correction', "
            ":kind, :raw, :norm, :a, :reason)"
        ),
        {
            "i": correction_id, "c": case_id, "k": key, "kind": kind, "raw": value_raw,
            "norm": value_norm, "a": actor_id, "reason": reason.strip()[:500],
        },
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="finding.correction",
        object_type="finding", object_id=correction_id, meta={"field": key},
    )
    return correction_id


def confirm_finding(conn, *, actor_id: str, finding_id: str) -> None:
    finding = _case_of_finding(conn, finding_id)
    authorize(conn, actor_id, finding["case_id"], "review.approve")
    conn.execute(
        text("UPDATE findings SET confirmed_by = :a WHERE id = :i"),
        {"a": actor_id, "i": finding_id},
    )
    audit_service.record(
        conn, actor_id=actor_id, case_id=finding["case_id"], action="finding.confirm",
        object_type="finding", object_id=finding_id,
    )
