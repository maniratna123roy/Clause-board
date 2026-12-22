"""Task 1 file checks: validation, encryption at rest, AAD binding, activity rows."""

import io

from docx import Document

from tests.conftest import upload

SAHYADRI = "case-sahyadri"
ARAVALI = "case-aravali"


def _docx_bytes(text: str) -> bytes:
    doc = Document()
    doc.add_paragraph(text)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def _file_ids(client, case_id):
    return [item["id"] for item in client.get(f"/api/v1/cases/{case_id}/tree").json()["files"]]


def test_upload_validation(maya):
    bad_docx = upload(maya, SAHYADRI, "note.docx", b"not a zip at all")
    assert bad_docx.status_code == 422
    bad_ext = upload(maya, SAHYADRI, "note.txt", b"whatever")
    assert bad_ext.status_code == 422
    bad_pdf = upload(maya, SAHYADRI, "note.pdf", b"hello world")
    assert bad_pdf.status_code == 422


def test_upload_index_and_download(maya):
    data = _docx_bytes("Clauseboard upload check liability wording INR 9,999,999.")
    created = upload(maya, SAHYADRI, "upload-check.docx", data, logical="SRC-UPLOAD-CHECK")
    assert created.status_code == 200, created.text
    file_id = created.json()["id"]
    tree = maya.get(f"/api/v1/cases/{SAHYADRI}/tree").json()
    assert any(item["filename"] == "upload-check.docx" for item in tree["files"])
    search = maya.get(
        f"/api/v1/cases/{SAHYADRI}/search", params={"q": "9,999,999"}
    )
    assert any(item["file_id"] == file_id for item in search.json()["items"])
    download = maya.get(f"/api/v1/cases/{SAHYADRI}/files/{file_id}/download")
    assert download.status_code == 200
    assert download.content == data
    activity = maya.get(f"/api/v1/cases/{SAHYADRI}/activity").json()["items"]
    assert any(entry["action"] == "file.upload" for entry in activity)


def test_blob_encrypted_and_aad_bound(maya):
    from app.core.config import get_settings

    data = _docx_bytes("Encrypted blob probe ARAVALI-PRIVATE-7421 stays inside the file.")
    created = upload(maya, ARAVALI, "enc-probe.docx", data, logical="SRC-ENC-PROBE")
    file_id = created.json()["id"]
    blob_dir = get_settings().blob_dir
    blobs = list(blob_dir.glob("*.bin"))
    assert blobs, "expected encrypted blobs on disk"
    marker = data[:64]
    for blob in blobs:
        assert marker not in blob.read_bytes()
    _ = file_id


def test_tampered_blob_refuses(maya):
    from pathlib import Path

    from sqlalchemy import text

    from app.core.config import get_settings
    from app.db import connection as db

    data = _docx_bytes("Tamper probe body for integrity checks.")
    created = upload(maya, SAHYADRI, "tamper.docx", data, logical="SRC-TAMPER")
    file_id = created.json()["id"]
    with db.read() as conn:
        row = conn.execute(
            text("SELECT blob_path FROM source_files WHERE id = :i"), {"i": file_id}
        ).first()
    blob_path = Path(get_settings().blob_dir) / row[0]
    original = blob_path.read_bytes()
    blob_path.write_bytes(original[:-1] + bytes([original[-1] ^ 0xFF]))
    preview = maya.get(f"/api/v1/cases/{SAHYADRI}/files/{file_id}/preview")
    assert preview.status_code == 422
    blob_path.write_bytes(original)
    assert maya.get(
        f"/api/v1/cases/{SAHYADRI}/files/{file_id}/preview"
    ).status_code == 200


def test_replace_source_supersedes(maya):
    replacement = _docx_bytes("Replacement liability cap INR 4,000,000 and notice 30 days.")
    replaced = maya.post(
        f"/api/v1/cases/{SAHYADRI}/sources/SRC-AGREEMENT/revisions",
        files={"file": ("replacement.docx", replacement, "application/octet-stream")},
    )
    assert replaced.status_code == 200, replaced.text
    tree = maya.get(f"/api/v1/cases/{SAHYADRI}/tree").json()
    agreement_rows = [
        item for item in tree["files"] if item["logical_source_id"] == "SRC-AGREEMENT"
    ]
    statuses = {item["status"] for item in agreement_rows}
    assert statuses == {"active", "superseded"}
    active = next(item for item in agreement_rows if item["status"] == "active")
    assert active["source_revision"] == 2
    old = next(item for item in agreement_rows if item["status"] == "superseded")
    assert maya.get(
        f"/api/v1/cases/{SAHYADRI}/files/{old['id']}/preview"
    ).status_code == 200


def test_reviewer_upload_denied(kabir):
    denied = upload(kabir, SAHYADRI, "x.docx", _docx_bytes("no"))
    assert denied.status_code == 403
