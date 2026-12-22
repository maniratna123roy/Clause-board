"""Firm management: registration, clients, invites, roles, deactivation."""

from tests.conftest import _client, as_user, register_firm


def _members(partner):
    return partner.get("/api/v1/firm").json()["members"]


def test_register_firm_create_client_and_case():
    lead = _client()
    me, payload = register_firm(lead, "fm1")
    assert me["role"] == "partner"
    client_created = lead.post("/api/v1/firm/clients", json={"name": "Nova Industries"})
    assert client_created.status_code == 200, client_created.text
    client_id = client_created.json()["id"]
    case = lead.post(
        "/api/v1/cases",
        json={"name": "Nova acquisition", "client_id": client_id},
    )
    assert case.status_code == 200, case.text
    assert case.json()["my_role"] == "partner"
    clients = lead.get("/api/v1/firm/clients").json()["items"]
    assert any(item["name"] == "Nova Industries" for item in clients)


def test_editor_cannot_use_firm_routes():
    lead = _client()
    _me, _payload = register_firm(lead, "fm2")
    invited = lead.post(
        "/api/v1/firm/invitations",
        json={"email": "kiran@fm2.example", "role": "editor"},
    )
    assert invited.status_code == 200, invited.text
    token = invited.json()["token"]
    accepted = _client().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Kiran Shah", "password": "demo-kiran-4455"},
    )
    assert accepted.status_code == 200, accepted.text
    kiran = as_user("kiran@fm2.example", "demo-kiran-4455")
    assert kiran.get("/api/v1/me").json()["role"] == "editor"
    assert kiran.get("/api/v1/firm").status_code == 403
    assert kiran.post("/api/v1/cases", json={"name": "Sneaky case"}).status_code == 403


def test_sole_firm_partner_cannot_be_demoted_or_deactivated():
    lead = _client()
    me, _payload = register_firm(lead, "fm3")
    own_id = me["id"]
    assert lead.patch(
        f"/api/v1/firm/members/{own_id}", json={"role": "editor"}
    ).status_code == 422
    assert lead.delete(f"/api/v1/firm/members/{own_id}").status_code == 422


def test_firm_deactivation_revokes_case_access():
    lead = _client()
    me, _payload = register_firm(lead, "fm4")
    case = lead.post(
        "/api/v1/cases", json={"name": "Deactivation case", "new_client_name": "Orbit Ltd"}
    )
    case_id = case.json()["id"]
    invited = lead.post(
        "/api/v1/firm/invitations",
        json={"email": " tara@fm4.example".strip(), "role": "editor"},
    )
    token = invited.json()["token"]
    _client().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Tara Bose", "password": "demo-tara-6612"},
    )
    tara_id = next(
        member["id"] for member in _members(lead) if "tara@" in member["email"]
    )
    assigned = lead.put(
        f"/api/v1/cases/{case_id}/members/{tara_id}", json={"role": "editor"}
    )
    assert assigned.status_code == 200, assigned.text
    tara = as_user("tara@fm4.example", "demo-tara-6612")
    assert tara.get(f"/api/v1/cases/{case_id}/tree").status_code == 200
    deactivated = lead.delete(f"/api/v1/firm/members/{tara_id}")
    assert deactivated.status_code == 200, deactivated.text
    assert all("tara@" not in member["email"] for member in _members(lead))
    assert tara.get("/api/v1/me").status_code == 200
    assert tara.get(f"/api/v1/cases/{case_id}").status_code == 404
    assert tara.get(f"/api/v1/cases/{case_id}/tree").status_code == 404
    assert tara.get("/api/v1/cases").json()["items"] == []


def test_pending_invitation_link_is_listed_again():
    lead = _client()
    register_firm(lead, "fm6")
    created = lead.post(
        "/api/v1/firm/invitations",
        json={"email": "amit@fm6.example", "role": "editor"},
    )
    assert created.status_code == 200, created.text
    token = created.json()["token"]
    invitation_id = created.json()["id"]
    listed = lead.get("/api/v1/firm/invitations").json()["items"]
    row = next(item for item in listed if item["id"] == invitation_id)
    assert row["state"] == "Pending"
    assert row["token"] == token
    assert lead.get(f"/api/v1/invitations/{token}").status_code == 200


def test_firm_role_change_updates_case_ceiling():
    lead = _client()
    me, _payload = register_firm(lead, "fm5")
    case = lead.post(
        "/api/v1/cases", json={"name": "Ceiling case", "new_client_name": "Vega Ltd"}
    )
    case_id = case.json()["id"]
    invited = lead.post(
        "/api/v1/firm/invitations",
        json={"email": "omar@fm5.example", "role": "partner"},
    )
    token = invited.json()["token"]
    _client().post(
        f"/api/v1/invitations/{token}/accept",
        json={"name": "Omar Qureshi", "password": "demo-omar-8890"},
    )
    omar_id = next(member["id"] for member in _members(lead) if "omar@" in member["email"])
    assert lead.put(
        f"/api/v1/cases/{case_id}/members/{omar_id}", json={"role": "partner"}
    ).status_code == 200
    demoted = lead.patch(f"/api/v1/firm/members/{omar_id}", json={"role": "editor"})
    assert demoted.status_code == 422
    members = lead.put(
        f"/api/v1/cases/{case_id}/members/{omar_id}", json={"role": "editor"}
    )
    assert members.status_code == 200
    assert lead.patch(
        f"/api/v1/cases/{case_id}/members/{omar_id}", json={"role": "reviewer"}
    ).status_code == 200
    assert lead.patch(
        f"/api/v1/firm/members/{omar_id}", json={"role": "editor"}
    ).status_code == 200
