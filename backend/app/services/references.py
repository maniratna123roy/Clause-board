"""After a source replacement: check which comment quotes and citations survive."""

import difflib

from sqlalchemy import text

from app.core.errors import NotFound
from app.security.authorize import authorize
from app.services.extraction import SENTENCE_SPLIT


def _block_list(conn, source_file_id: str) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT block_id, idx, type, text FROM source_blocks "
            "WHERE source_file_id = :f ORDER BY idx"
        ),
        {"f": source_file_id},
    ).fetchall()
    blocks = []
    heading = ""
    for block_id, idx, block_type, text_value in rows:
        if block_type == "heading":
            heading = text_value
        blocks.append(
            {
                "block_id": block_id, "idx": idx, "type": block_type,
                "text": text_value, "heading": heading or f"Paragraph {idx + 1}",
            }
        )
    return blocks


def _classify(quote: str, blocks: list[dict]) -> tuple[str, str | None, str]:
    for block in blocks:
        if quote in block["text"]:
            return "Still valid", block["heading"], f"Found in {block['heading']}."
    best_ratio = 0.0
    best_block = None
    for block in blocks:
        for sentence in SENTENCE_SPLIT.split(block["text"]):
            candidate = sentence.strip()
            if not candidate:
                continue
            ratio = difflib.SequenceMatcher(None, quote, candidate, autojunk=False).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_block = block
    if best_ratio >= 0.55 and best_block is not None:
        return (
            "Needs another look",
            best_block["heading"],
            f"Not found verbatim. Closest wording is in {best_block['heading']}.",
        )
    return "Location unresolved", None, "Not found in this source revision."


def check_references_against(conn, *, user_id: str, case_id: str,
                             source_file_id: str) -> dict:
    authorize(conn, user_id, case_id, "case.view")
    file_row = conn.execute(
        text("SELECT id FROM source_files WHERE id = :f AND case_id = :c"),
        {"f": source_file_id, "c": case_id},
    ).first()
    if file_row is None:
        raise NotFound()
    blocks = _block_list(conn, source_file_id)
    items: list[dict] = []
    comments = conn.execute(
        text(
            "SELECT id, anchor_quote FROM comments "
            "WHERE case_id = :c AND parent_id IS NULL ORDER BY created_at"
        ),
        {"c": case_id},
    ).fetchall()
    for comment_id, quote in comments:
        if not quote:
            continue
        status, where, note = _classify(quote, blocks)
        items.append(
            {"kind": "comment", "id": comment_id, "quote": quote, "status": status,
             "where": where, "note": note}
        )
    citations = conn.execute(
        text(
            "SELECT id, field_key, quote FROM findings "
            "WHERE case_id = :c AND origin = 'extracted' AND quote IS NOT NULL "
            "AND source_file_id != :f ORDER BY created_at"
        ),
        {"c": case_id, "f": source_file_id},
    ).fetchall()
    for finding_id, field_key, quote in citations:
        status, where, note = _classify(quote, blocks)
        items.append(
            {"kind": f"citation:{field_key}", "id": finding_id, "quote": quote,
             "status": status, "where": where, "note": note}
        )
    return {"source_file_id": source_file_id, "items": items}
