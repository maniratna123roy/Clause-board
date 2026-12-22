"""Test fixtures: fresh reset per session, clients signed in as seeded users."""

import os
import tempfile
from pathlib import Path

import pytest

_TMP = Path(tempfile.mkdtemp(prefix="clauseboard-tests-"))
os.environ["DATABASE_PATH"] = str(_TMP / "workspace.db")
os.environ["BLOB_DIR"] = str(_TMP / "blobs")
os.environ["KEY_DIR"] = str(_TMP / "keys")
os.environ["DEV_TOOLS"] = "1"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:3000"


@pytest.fixture(scope="session", autouse=True)
def fresh_db():
    from fastapi.testclient import TestClient

    from app import cli
    from app.db import connection as db
    from app.main import app

    db.reset_engine()
    cli.reset()
    with TestClient(app) as client:  # startup applies migrations idempotently
        client.get("/api/v1/me")
    yield


def _client() -> "object":
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


def as_user(email: str, password: str):
    client = _client()
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return client


@pytest.fixture(scope="session")
def maya():
    return as_user("maya@mehtarao.example", "demo-maya-2481")


def upload(client, case_id: str, filename: str, data: bytes, logical: str | None = None):
    files = {"file": (filename, data, "application/octet-stream")}
    form = {}
    if logical:
        form["logical_source_id"] = logical
    return client.post(f"/api/v1/cases/{case_id}/files", files=files, data=form)


def docx_from_blocks(blocks) -> bytes:
    import io

    from docx import Document

    document = Document()
    for block in blocks:
        if isinstance(block, str):
            document.add_paragraph(block)
            continue
        style = block.get("style")
        paragraph = document.add_paragraph(style=style) if style else document.add_paragraph()
        if "runs" in block:
            for text, marks in block["runs"]:
                run = paragraph.add_run(text)
                if "bold" in marks:
                    run.bold = True
                if "italic" in marks:
                    run.italic = True
        else:
            paragraph.add_run(block.get("text", ""))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def make_document(client, case_id: str, title: str, blocks, logical: str | None = None):
    import uuid

    data = docx_from_blocks(blocks)
    filename = f"{title.replace(' ', '_')}.docx"
    created = upload(
        client, case_id, filename, data,
        logical=logical or f"SRC-{uuid.uuid4().hex[:8].upper()}",
    )
    assert created.status_code == 200, created.text
    file_id = created.json()["id"]
    imported = client.post(
        f"/api/v1/files/{file_id}/import-as-document", json={"title": title}
    )
    assert imported.status_code == 200, imported.text
    body = imported.json()
    body["file_id"] = file_id
    return body


def make_fresh_team(slug: str) -> dict:
    partner = _client()
    register_firm(partner, slug)
    partner_id = partner.get("/api/v1/me").json()["id"]
    case_res = partner.post(
        "/api/v1/cases",
        json={"name": f"Case {slug}", "new_client_name": f"Client {slug}"},
    )
    assert case_res.status_code == 200, case_res.text
    case_id = case_res.json()["id"]
    email = f"ed-{slug}@{slug}.example"
    password = f"demo-{slug}-4411"
    inv = partner.post(
        "/api/v1/firm/invitations", json={"email": email, "role": "editor"}
    )
    assert inv.status_code == 200, inv.text
    token = inv.json()["token"]
    accepted = _client().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": f"Editor {slug}", "password": password},
    )
    assert accepted.status_code == 200, accepted.text
    directory = partner.get("/api/v1/firm").json()
    editor_id = next(m["id"] for m in directory["members"] if m["email"] == email)
    assigned = partner.put(
        f"/api/v1/cases/{case_id}/members/{editor_id}", json={"role": "editor"}
    )
    assert assigned.status_code == 200, assigned.text
    editor = as_user(email, password)
    return {
        "partner": partner, "editor": editor, "case_id": case_id,
        "partner_id": partner_id, "editor_id": editor_id,
        "email": email, "password": password,
    }


def register_firm(client, slug: str):
    payload = {
        "firm_name": f"Firm {slug}",
        "name": f"Lead {slug}",
        "email": f"lead-{slug}@{slug}.example",
        "password": f"demo-{slug}-1234",
    }
    response = client.post("/api/v1/auth/register-firm", json=payload)
    assert response.status_code == 200, response.text
    body = response.json()
    return body, payload


@pytest.fixture(scope="session")
def arjun():
    return as_user("arjun@mehtarao.example", "demo-arjun-3760")


@pytest.fixture(scope="session")
def nisha():
    return as_user("nisha@mehtarao.example", "demo-nisha-9415")


@pytest.fixture(scope="session")
def kabir():
    return as_user("kabir@outside.example", "demo-kabir-5572")


@pytest.fixture(scope="session")
def leena():
    return as_user("leena@iyermenon.example", "demo-leena-6630")
