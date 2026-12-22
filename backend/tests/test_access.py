"""Task 1 checks: allowed reads, denial matrix, invitations, revocation, isolation."""

from tests.conftest import as_user, register_firm, upload

ARAVALI = "case-aravali"
SAHYADRI = "case-sahyadri"
MALABAR = "case-malabar"
CANARY_ARAVALI = "ARAVALI-PRIVATE-7421"
CANARY_MALABAR = "MALABAR-PRIVATE-3902"


def _tree(client, case_id):
    return client.get(f"/api/v1/cases/{case_id}/tree")


def _file_ids(client, case_id):
    tree = _tree(client, case_id).json()
    return [item["id"] for item in tree["files"]]


def test_allowed_reads(maya, nisha, leena, kabir):
    assert _tree(maya, ARAVALI).status_code == 200
    assert _tree(maya, SAHYADRI).status_code == 200
    assert _tree(nisha, SAHYADRI).status_code == 200
    assert _tree(kabir, SAHYADRI).status_code == 200
    assert _tree(leena, MALABAR).status_code == 200


def test_denied_reads_matrix(maya, nisha, arjun, kabir, leena):
    aravali_file = _file_ids(maya, ARAVALI)[0]
    sahyadri_file = _file_ids(maya, SAHYADRI)[0]
    malabar_file = _file_ids(leena, MALABAR)[0]
    vectors = [
        (nisha, ARAVALI, aravali_file),
        (arjun, ARAVALI, aravali_file),
        (kabir, ARAVALI, aravali_file),
        (leena, ARAVALI, aravali_file),
        (maya, MALABAR, malabar_file),
        (nisha, MALABAR, malabar_file),
        (kabir, MALABAR, malabar_file),
        (arjun, MALABAR, malabar_file),
        (leena, SAHYADRI, sahyadri_file),
    ]
    for client, case_id, file_id in vectors:
        assert client.get(f"/api/v1/cases/{case_id}").status_code == 404
        assert client.get(f"/api/v1/cases/{case_id}/tree").status_code == 404
        preview = client.get(f"/api/v1/cases/{case_id}/files/{file_id}/preview")
        assert preview.status_code == 404
        assert CANARY_ARAVALI not in preview.text and CANARY_MALABAR not in preview.text
        download = client.get(f"/api/v1/cases/{case_id}/files/{file_id}/download")
        assert download.status_code in (403, 404)
        assert CANARY_ARAVALI not in download.text and CANARY_MALABAR not in download.text
        search = client.get(f"/api/v1/cases/{case_id}/search", params={"q": "reference"})
        assert search.status_code == 404
        assert CANARY_ARAVALI not in search.text and CANARY_MALABAR not in search.text
    missing = client.get("/api/v1/cases/case-none/tree")
    assert missing.status_code == 404


def test_cross_case_file_id_is_idor_safe(maya, leena):
    aravali_file = _file_ids(maya, ARAVALI)[0]
    mixed = leena.get(f"/api/v1/cases/{MALABAR}/files/{aravali_file}/preview")
    assert mixed.status_code == 404
    wrong_case = maya.get(f"/api/v1/cases/{SAHYADRI}/files/{aravali_file}/preview")
    assert wrong_case.status_code == 404


def test_search_scoped_and_hit(maya, leena, kabir):
    hit = maya.get(f"/api/v1/cases/{SAHYADRI}/search", params={"q": "liability"})
    assert hit.status_code == 200
    assert hit.json()["items"]
    leak_malabar = maya.get(
        f"/api/v1/cases/{SAHYADRI}/search", params={"q": CANARY_MALABAR}
    )
    assert leak_malabar.json()["items"] == []
    leak_aravali = leena.get(
        f"/api/v1/cases/{MALABAR}/search", params={"q": CANARY_ARAVALI}
    )
    assert leak_aravali.json()["items"] == []
    reviewer = kabir.get(f"/api/v1/cases/{SAHYADRI}/search", params={"q": "liability"})
    assert reviewer.status_code == 200


def test_reviewer_cannot_upload_or_download(kabir, maya):
    file_id = _file_ids(maya, SAHYADRI)[0]
    preview = kabir.get(f"/api/v1/cases/{SAHYADRI}/files/{file_id}/preview")
    assert preview.status_code == 200
    download = kabir.get(f"/api/v1/cases/{SAHYADRI}/files/{file_id}/download")
    assert download.status_code == 403
    denied = upload(kabir, SAHYADRI, "x.docx", b"nope")
    assert denied.status_code == 403


def test_role_permissions_on_write_routes(kabir, nisha, maya):
    assert kabir.put(
        f"/api/v1/cases/{SAHYADRI}/members/user-nisha",
        json={"role": "reviewer"},
    ).status_code == 403
    assert nisha.post(
        f"/api/v1/cases/{SAHYADRI}/invitations", json={"email": "x@outside.example"}
    ).status_code == 403
    assert kabir.get("/api/v1/firm").status_code == 403
    assert maya.get("/api/v1/firm").status_code == 200


def _new_case(partner_client, slug: str) -> str:
    response = partner_client.post(
        "/api/v1/cases",
        json={"name": f"Case {slug}", "new_client_name": f"Client {slug}"},
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_register_firm_and_create_case():
    from tests.conftest import _client

    lead_client = _client()
    me, payload = register_firm(lead_client, "iso1")
    assert me["role"] == "partner"
    case_id = _new_case(lead_client, "iso1")
    listed = lead_client.get("/api/v1/cases").json()["items"]
    assert [item["id"] for item in listed] == [case_id]
    assert lead_client.get("/api/v1/cases/case-sahyadri").status_code == 404


def test_case_invitation_single_use_and_expiry(maya):
    created = maya.post(
        f"/api/v1/cases/{SAHYADRI}/invitations",
        json={"email": "priya@outside.example"},
    )
    assert created.status_code == 200, created.text
    token = created.json()["token"]
    listed = maya.get(f"/api/v1/cases/{SAHYADRI}/invitations").json()["items"]
    row = next(item for item in listed if item["id"] == created.json()["id"])
    assert row["state"] == "Pending"
    assert row["token"] == token
    details = maya.get(f"/api/v1/invitations/{token}")
    assert details.status_code == 200
    assert details.json()["role"] == "reviewer"

    fresh = _anon()
    accepted = fresh.post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Priya Nair", "password": "demo-priya-9931"},
    )
    assert accepted.status_code == 200, accepted.text
    priya = as_user("priya@outside.example", "demo-priya-9931")
    me = priya.get("/api/v1/me").json()
    assert me["role"] == "reviewer"
    assert me["case_ids"] == [SAHYADRI]
    again = _anon().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Priya Nair", "password": "demo-priya-9931"},
    )
    assert again.status_code == 404

    expired = maya.post(
        f"/api/v1/cases/{SAHYADRI}/invitations",
        json={"email": "late@outside.example"},
    ).json()["token"]
    _force_expiry(expired)
    late = _anon().post(
        f"/api/v1/invitations/{expired}/accept",
        json={"name": "Late Guest", "password": "demo-late-5512"},
    )
    assert late.status_code == 404


def _anon():
    from tests.conftest import _client

    return _client()


def _force_expiry(token: str) -> None:
    import hashlib

    from app.db import connection as db

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with db.write_tx() as conn:
        from sqlalchemy import text

        conn.execute(
            text("UPDATE invitations SET expires_at = '2000-01-01T00:00:00Z' "
                 "WHERE token_hash = :h"),
            {"h": token_hash},
        )


def test_assigned_editor_sees_only_assigned(maya):
    created = maya.post(
        "/api/v1/firm/invitations",
        json={"email": "ravi@mehtarao.example", "role": "editor"},
    )
    assert created.status_code == 200, created.text
    token = created.json()["token"]
    accepted = _anon().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Ravi Menon", "password": "demo-ravi-7788"},
    )
    assert accepted.status_code == 200, accepted.text
    directory = maya.get("/api/v1/firm").json()
    ravi_id = next(
        member["id"] for member in directory["members"] if "ravi@" in member["email"]
    )
    new_case = _new_case(maya, "iso2")
    assigned = maya.put(
        f"/api/v1/cases/{new_case}/members/{ravi_id}", json={"role": "editor"}
    )
    assert assigned.status_code == 200, assigned.text
    ravi = as_user("ravi@mehtarao.example", "demo-ravi-7788")
    listed = [item["id"] for item in ravi.get("/api/v1/cases").json()["items"]]
    assert listed == [new_case]
    assert ravi.get(f"/api/v1/cases/{SAHYADRI}").status_code == 404
    assert ravi.get(f"/api/v1/cases/{SAHYADRI}/tree").status_code == 404
    assert ravi.get("/api/v1/firm").status_code == 403


def test_case_role_ceiling_and_last_partner(maya):
    directory = maya.get("/api/v1/firm").json()
    ravi_id = next(
        (member["id"] for member in directory["members"] if "ravi@" in member["email"]),
        None,
    )
    if ravi_id is None:
        created = maya.post(
            "/api/v1/firm/invitations",
            json={"email": "ravi@mehtarao.example", "role": "editor"},
        )
        token = created.json()["token"]
        _anon().post(
            f"/api/v1/invitations/{token}/accept",
            json={"name": "Ravi Menon", "password": "demo-ravi-7788"},
        )
        directory = maya.get("/api/v1/firm").json()
        ravi_id = next(
            member["id"] for member in directory["members"] if "ravi@" in member["email"]
        )
    assert maya.put(
        f"/api/v1/cases/{SAHYADRI}/members/{ravi_id}", json={"role": "partner"}
    ).status_code == 422
    assert maya.put(
        f"/api/v1/cases/{SAHYADRI}/members/{ravi_id}", json={"role": "reviewer"}
    ).status_code == 200
    assert maya.patch(
        f"/api/v1/cases/{SAHYADRI}/members/{ravi_id}", json={"role": "editor"}
    ).status_code == 200
    assert maya.patch(
        f"/api/v1/cases/{SAHYADRI}/members/user-maya", json={"role": "editor"}
    ).status_code == 422
    assert maya.delete(
        f"/api/v1/cases/{SAHYADRI}/members/user-maya"
    ).status_code == 422


def test_rest_revocation_blocks_everything(maya, nisha):
    removed = maya.delete(f"/api/v1/cases/{SAHYADRI}/members/user-nisha")
    assert removed.status_code == 200, removed.text
    assert nisha.get("/api/v1/me").status_code == 200
    assert [item["id"] for item in nisha.get("/api/v1/cases").json()["items"]] == []
    assert nisha.get(f"/api/v1/cases/{SAHYADRI}").status_code == 404
    assert nisha.get(f"/api/v1/cases/{SAHYADRI}/tree").status_code == 404
    assert nisha.get(
        f"/api/v1/cases/{SAHYADRI}/search", params={"q": "liability"}
    ).status_code == 404
    activity = maya.get(f"/api/v1/cases/{SAHYADRI}/activity").json()["items"]
    assert any(entry["action"] == "member.remove" for entry in activity)


def test_created_data_isolated():
    from tests.conftest import _client

    lead_client = _client()
    me, _payload = register_firm(lead_client, "iso3")
    case_id = _new_case(lead_client, "iso3")
    created = lead_client.post(
        "/api/v1/firm/invitations",
        json={"email": "deepa@iso3.example", "role": "editor"},
    )
    token = created.json()["token"]
    _anon().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Deepa Rao", "password": "demo-deepa-3311"},
    )
    directory = lead_client.get("/api/v1/firm").json()
    deepa_id = next(
        member["id"] for member in directory["members"] if "deepa@" in member["email"]
    )
    assert lead_client.put(
        f"/api/v1/cases/{case_id}/members/{deepa_id}", json={"role": "editor"}
    ).status_code == 200
    deepa = as_user("deepa@iso3.example", "demo-deepa-3311")
    assert deepa.get(f"/api/v1/cases/{case_id}/tree").status_code == 200
    assert deepa.get(f"/api/v1/cases/{SAHYADRI}/tree").status_code == 404
    assert deepa.get(f"/api/v1/cases/{ARAVALI}/tree").status_code == 404
    assert deepa.get(f"/api/v1/cases/{MALABAR}/tree").status_code == 404
    _ = me
