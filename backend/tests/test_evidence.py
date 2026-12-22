"""Phase 3 checks: review table, corrections, comments, source replacement references."""

from tests.conftest import make_document, make_fresh_team, upload

LIABILITY_V1 = (
    "The Seller’s aggregate liability under this agreement shall not exceed INR 3,000,000."
)
EFFECTIVE_V1 = "This agreement takes effect on 15 June 2027."
UNIQUE_V1 = "The parties keep a separate parking covenant for visitors."
CONSTANT_LINE = "The parties keep a confidential summary schedule."
LIABILITY_V2 = (
    "The Seller’s aggregate liability under this agreement shall not exceed INR 4,000,000."
)
EFFECTIVE_V2 = "This agreement takes effect on 1 July 2027."
NOTICE_V2 = "Either party may end this agreement with 30 days written notice."


def _fresh_doc_with_source(slug: str):
    team = make_fresh_team(slug)
    partner = team["partner"]
    case_id = team["case_id"]
    blocks = [
        {"style": "Heading 2", "text": "1. Liability cap"},
        LIABILITY_V1,
        {"style": "Heading 2", "text": "2. Effective date"},
        EFFECTIVE_V1,
        {"style": "Heading 2", "text": "3. Parking"},
        UNIQUE_V1,
        {"style": "Heading 2", "text": "4. Schedules"},
        CONSTANT_LINE,
    ]
    created = make_document(
        partner, case_id, f"Draft {slug}", blocks, logical=f"SRC-{slug.upper()}"
    )
    extracted = partner.post(f"/api/v1/cases/{case_id}/findings/extract")
    assert extracted.status_code == 200, extracted.text
    return team, created


def test_review_table_v1_terms(maya):
    findings = maya.get("/api/v1/cases/case-sahyadri/findings").json()["fields"]
    by_key = {field["field_key"]: field for field in findings}
    effective = by_key["effective_date"]
    assert effective["status"] == "Different values"
    values = {row["value_raw"] for row in effective["rows"]}
    assert {"15 June 2027", "1 July 2027"}.issubset(values)
    cap = by_key["liability_cap"]
    assert cap["status"] == "Different values"
    assert any(row["value_raw"] == "INR 4,000,000" for row in cap["rows"])
    notice = by_key["notice_period_days"]
    assert notice["status"] == "Unknown"
    assert notice["rows"], "expected unknown notice rows from the sample pack"
    for row in notice["rows"]:
        assert row["kind"] == "unknown"
        assert row["value_norm"] != "0"
        assert "0 days" not in row["value_raw"]
    assert all(row["quote"] and row["source_file_id"] for row in notice["rows"])


def test_amount_extraction_indian_grouping_and_notice_unknown():
    team = make_fresh_team("amounts")
    partner = team["partner"]
    case_id = team["case_id"]
    blocks = [
        "The liability cap for this matter is INR 18,75,000.",
        "Notice period: undecided.",
    ]
    created = make_document(partner, case_id, "Amounts note", blocks)
    extracted = partner.post(f"/api/v1/cases/{case_id}/findings/extract")
    assert extracted.status_code == 200
    fields = partner.get(f"/api/v1/cases/{case_id}/findings").json()["fields"]
    by_key = {field["field_key"]: field for field in fields}
    caps = by_key["liability_cap"]["rows"]
    assert any(row["value_norm"] == "1875000" for row in caps)
    notice = by_key["notice_period_days"]["rows"]
    assert notice and all(row["kind"] == "unknown" for row in notice)
    _ = created


def test_correction_provenance():
    team, created = _fresh_doc_with_source("provenance")
    partner = team["partner"]
    case_id = team["case_id"]
    fields = partner.get(f"/api/v1/cases/{case_id}/findings").json()["fields"]
    cap_field = next(f for f in fields if f["field_key"] == "liability_cap")
    original = cap_field["rows"][0]
    corrected = partner.post(
        f"/api/v1/findings/{original['id']}/correct",
        json={"value_raw": "4,000,000", "reason": "Client confirmed by email."},
    )
    assert corrected.status_code == 200, corrected.text
    # replace source with v2 (same logical id) through the real endpoint
    v2_blocks = [
        {"style": "Heading 2", "text": "1. Effective date"},
        EFFECTIVE_V2,
        {"style": "Heading 2", "text": "2. Liability cap"},
        LIABILITY_V2,
        {"style": "Heading 2", "text": "3. Notice"},
        NOTICE_V2,
        {"style": "Heading 2", "text": "4. Schedules"},
        CONSTANT_LINE,
    ]
    replaced = partner.post(
        f"/api/v1/cases/{case_id}/sources/SRC-PROVENANCE/revisions",
        files={"file": ("v2.docx", _docx(v2_blocks), "application/octet-stream")},
    )
    assert replaced.status_code == 200, replaced.text
    fields = partner.get(f"/api/v1/cases/{case_id}/findings").json()["fields"]
    cap_rows = next(f for f in fields if f["field_key"] == "liability_cap")["rows"]
    four_million = [row for row in cap_rows if row["value_norm"] == "4000000"]
    assert len(four_million) >= 2
    origins = {row["origin"] for row in four_million}
    assert {"extracted", "lawyer_correction"}.issubset(origins)
    correction = next(row for row in four_million if row["origin"] == "lawyer_correction")
    assert "Not partner approval" in correction["provenance"]
    old_rows = [
        row for row in cap_rows
        if row["origin"] == "extracted" and row["value_norm"] == "3000000"
    ]
    assert old_rows and all(row["source_version"] == "Older version" for row in old_rows)
    notice_rows = next(
        f for f in fields if f["field_key"] == "notice_period_days"
    )["rows"]
    assert any(row["value_norm"] == "30" and row["kind"] == "days" for row in notice_rows)
    _ = created


def _docx(blocks) -> bytes:
    from tests.conftest import docx_from_blocks

    return docx_from_blocks(blocks)


def test_reference_validity_after_move_delete_v2():
    team, created = _fresh_doc_with_source("references")
    partner = team["partner"]
    case_id = team["case_id"]
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = partner.get(f"/api/v1/documents/{doc_id}").json()
    blocks = head["blocks"]
    liability_block = next(b for b in blocks if "3,000,000" in b["content"][0]["t"])
    effective_block = next(b for b in blocks if "15 June 2027" in b["content"][0]["t"])
    unique_block = next(b for b in blocks if "parking covenant" in b["content"][0]["t"])
    constant_block = next(b for b in blocks if "summary schedule" in b["content"][0]["t"])
    comments = {}
    for name, block, quote in (
        ("liability", liability_block, LIABILITY_V1),
        ("effective", effective_block, EFFECTIVE_V1),
        ("unique", unique_block, UNIQUE_V1),
        ("constant", constant_block, CONSTANT_LINE),
    ):
        response = partner.post(
            f"/api/v1/documents/{doc_id}/branches/{branch_id}/comments",
            json={"anchor_block_id": block["id"], "quote": quote, "body": f"Check {name}."},
        )
        assert response.status_code == 200, response.text
        comments[name] = response.json()
    rev = head["head_revision_id"]
    moved = partner.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "move-effective",
            "base_revision_id": rev,
            "type": "move_block",
            "block_id": effective_block["id"],
            "payload": {"after_block_id": liability_block["id"]},
        },
    )
    assert moved.json()["outcome"] == "applied"
    after_move = partner.get(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/comments"
    ).json()["items"]
    effective_row = next(c for c in after_move if c["id"] == comments["effective"]["id"])
    assert effective_row["location_status"] == "moved"
    rev2 = moved.json()["revision_id"]
    deleted = partner.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/ops",
        json={
            "op_id": "delete-unique",
            "base_revision_id": rev2,
            "type": "delete_block",
            "block_id": unique_block["id"],
            "payload": {},
        },
    )
    assert deleted.json()["outcome"] == "applied"
    after_delete = partner.get(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/comments"
    ).json()["items"]
    unique_row = next(c for c in after_delete if c["id"] == comments["unique"]["id"])
    assert unique_row["location_status"] == "unresolved"
    assert unique_row["anchor_quote"] == UNIQUE_V1
    v2_blocks = [
        {"style": "Heading 2", "text": "1. Effective date"},
        EFFECTIVE_V2,
        {"style": "Heading 2", "text": "2. Liability cap"},
        LIABILITY_V2,
        {"style": "Heading 2", "text": "3. Notice"},
        NOTICE_V2,
        {"style": "Heading 2", "text": "4. Schedules"},
        CONSTANT_LINE,
    ]
    replaced = partner.post(
        f"/api/v1/cases/{case_id}/sources/SRC-REFERENCES/revisions",
        files={"file": ("v2.docx", _docx(v2_blocks), "application/octet-stream")},
    )
    assert replaced.status_code == 200, replaced.text
    new_file = replaced.json()["file_id"]
    report = partner.get(
        f"/api/v1/cases/{case_id}/references/check", params={"source": new_file}
    )
    assert report.status_code == 200, report.text
    items = report.json()["items"]
    by_quote = {}
    for item in items:
        by_quote.setdefault(item["quote"], []).append(item["status"])
    assert by_quote[CONSTANT_LINE] == ["Still valid"]
    assert by_quote[LIABILITY_V1]
    assert all(status == "Needs another look" for status in by_quote[LIABILITY_V1])
    assert by_quote[UNIQUE_V1] == ["Location unresolved"]


def test_comment_reply_resolve_reopen():
    team = make_fresh_team("comments")
    partner = team["partner"]
    case_id = team["case_id"]
    blocks = ["The Seller’s aggregate liability shall not exceed INR 3,000,000."]
    created = make_document(partner, case_id, "Comment note", blocks)
    doc_id, branch_id = created["document_id"], created["branch_id"]
    head = partner.get(f"/api/v1/documents/{doc_id}").json()
    block = head["blocks"][0]
    quote = "aggregate liability"
    created_comment = partner.post(
        f"/api/v1/documents/{doc_id}/branches/{branch_id}/comments",
        json={"anchor_block_id": block["id"], "quote": quote, "body": "Is this right?"},
    )
    assert created_comment.status_code == 200
    comment_id = created_comment.json()["id"]
    reply = partner.post(
        f"/api/v1/comments/{comment_id}/replies", json={"body": "Checking."}
    )
    assert reply.status_code == 200
    resolved = partner.post(f"/api/v1/comments/{comment_id}/resolve")
    assert resolved.json()["status"] == "resolved"
    reopened = partner.post(f"/api/v1/comments/{comment_id}/reopen")
    assert reopened.json()["status"] == "open"
    _ = upload  # keep helper imported for clarity
