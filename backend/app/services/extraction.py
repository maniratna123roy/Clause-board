"""Deterministic extraction of dates, amounts and notice period with provenance."""

import re
import uuid

from sqlalchemy import text

from app.security.authorize import authorize
from app.services import audit as audit_service

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11,
    "december": 12,
}
DATE_RE = re.compile(
    r"(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+(\d{4})",
    re.I,
)
INR_RE = re.compile(r"INR\s*([\d,]+)", re.I)
DAYS_RE = re.compile(r"(\d+)\s+(?:calendar\s+)?days?", re.I)
NEGATION_RE = re.compile(
    r"no notice period|not yet decided|undecided|not agreed|no notice|to be (?:agreed|decided)",
    re.I,
)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?।])\s+")


def _uid() -> str:
    return uuid.uuid4().hex


def _sentences(value: str) -> list[tuple[str, int]]:
    result: list[tuple[str, int]] = []
    cursor = 0
    for piece in SENTENCE_SPLIT.split(value):
        stripped = piece.strip()
        if stripped:
            index = value.find(stripped, cursor)
            result.append((stripped, index if index >= 0 else cursor))
        cursor += len(piece)
    return result


def extract_from_block(block_text_value: str) -> list[dict]:
    findings: list[dict] = []
    for sentence, offset in _sentences(block_text_value):
        lowered = sentence.lower()
        if re.search(r"\b(takes effect|effective date|starts)\b", lowered):
            match = DATE_RE.search(sentence)
            if match:
                day = int(match.group(1))
                month = MONTHS[match.group(2).lower()]
                year = int(match.group(3))
                findings.append(
                    {
                        "field_key": "effective_date", "kind": "date",
                        "value_raw": match.group(0),
                        "value_norm": f"{year:04d}-{month:02d}-{day:02d}",
                        "quote": sentence, "quote_start": offset,
                        "quote_end": offset + len(sentence),
                    }
                )
        if re.search(r"\b(liability|cap)\b", lowered):
            match = INR_RE.search(sentence)
            if match:
                raw_digits = match.group(1).replace(",", "")
                if raw_digits.isdigit():
                    findings.append(
                        {
                            "field_key": "liability_cap", "kind": "amount",
                            "value_raw": match.group(0),
                            "value_norm": str(int(raw_digits)),
                            "quote": sentence, "quote_start": offset,
                            "quote_end": offset + len(sentence),
                        }
                    )
        if "notice" in lowered:
            days_match = DAYS_RE.search(sentence)
            if days_match:
                findings.append(
                    {
                        "field_key": "notice_period_days", "kind": "days",
                        "value_raw": days_match.group(0),
                        "value_norm": str(int(days_match.group(1))),
                        "quote": sentence, "quote_start": offset,
                        "quote_end": offset + len(sentence),
                    }
                )
            elif NEGATION_RE.search(sentence):
                findings.append(
                    {
                        "field_key": "notice_period_days", "kind": "unknown",
                        "value_raw": sentence,
                        "value_norm": "unknown",
                        "quote": sentence, "quote_start": offset,
                        "quote_end": offset + len(sentence),
                    }
                )
    return findings


def extract_findings(conn, *, actor_id: str, case_id: str,
                     source_file_id: str | None = None) -> list[dict]:
    authorize(conn, actor_id, case_id, "doc.edit")
    params: dict = {"c": case_id}
    clause = ""
    if source_file_id:
        file_row = conn.execute(
            text("SELECT id FROM source_files WHERE id = :f AND case_id = :c"),
            {"f": source_file_id, "c": case_id},
        ).first()
        if file_row is None:
            from app.core.errors import NotFound

            raise NotFound()
        clause = " AND id = :f"
        params["f"] = source_file_id
    files = conn.execute(
        text(
            "SELECT id, status FROM source_files WHERE case_id = :c" + clause
            + " ORDER BY created_at"
        ),
        params,
    ).fetchall()
    inserted: list[dict] = []
    for file_id, status in files:
        if status == "archived":
            continue
        blocks = conn.execute(
            text(
                "SELECT block_id, text FROM source_blocks WHERE source_file_id = :f "
                "ORDER BY idx"
            ),
            {"f": file_id},
        ).fetchall()
        for block_id, text_value in blocks:
            for finding in extract_from_block(text_value):
                duplicate = conn.execute(
                    text(
                        "SELECT 1 FROM findings WHERE case_id = :c AND field_key = :k "
                        "AND source_file_id = :f AND source_block_id = :b "
                        "AND origin = 'extracted' AND value_norm = :v"
                    ),
                    {
                        "c": case_id, "k": finding["field_key"], "f": file_id,
                        "b": block_id, "v": finding["value_norm"],
                    },
                ).first()
                if duplicate is not None:
                    continue
                fid = _uid()
                conn.execute(
                    text(
                        "INSERT INTO findings (id, case_id, field_key, origin, kind, "
                        "value_raw, value_norm, source_file_id, source_block_id, quote, "
                        "quote_start, quote_end) VALUES (:i, :c, :k, 'extracted', :kind, "
                        ":raw, :norm, :f, :b, :q, :s, :e)"
                    ),
                    {
                        "i": fid, "c": case_id, "k": finding["field_key"],
                        "kind": finding["kind"], "raw": finding["value_raw"],
                        "norm": finding["value_norm"], "f": file_id, "b": block_id,
                        "q": finding["quote"], "s": finding["quote_start"],
                        "e": finding["quote_end"],
                    },
                )
                inserted.append({"id": fid, **finding, "source_file_id": file_id,
                                 "source_block_id": block_id})
    audit_service.record(
        conn, actor_id=actor_id, case_id=case_id, action="evidence.extract",
        object_type="case", object_id=case_id, meta={"inserted": len(inserted)},
    )
    return inserted
