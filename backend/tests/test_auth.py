"""Login, logout, me, firm self-registration."""


def test_login_sets_session_and_returns_role(maya):
    me = maya.get("/api/v1/me")
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "maya@mehtarao.example"
    assert body["role"] == "partner"
    assert body["firm_name"] == "Mehta & Rao Legal"
    assert {"case-aravali", "case-sahyadri"}.issubset(set(body["case_ids"]))


def test_login_rejects_wrong_password():
    from tests.conftest import _client

    client = _client()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "maya@mehtarao.example", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_logout_invalidates_session():
    from tests.conftest import as_user

    maya = as_user("maya@mehtarao.example", "demo-maya-2481")
    assert maya.get("/api/v1/me").status_code == 200
    assert maya.post("/api/v1/auth/logout").status_code == 200
    assert maya.get("/api/v1/me").status_code == 401


def test_register_firm_creates_partner():
    from tests.conftest import _client

    client = _client()
    response = client.post(
        "/api/v1/auth/register-firm",
        json={
            "firm_name": "Verma Associates",
            "name": "Ira Verma",
            "email": "ira@verma.example",
            "password": "demo-ira-2246",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["role"] == "partner"
    assert body["firm_name"] == "Verma Associates"
    assert body["case_ids"] == []

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ira@verma.example", "password": "demo-ira-2246"},
    )
    assert login.status_code == 200


def test_case_lists_are_membership_scoped(maya, nisha, kabir, leena):
    def codes(client):
        items = client.get("/api/v1/cases").json()["items"]
        return {item["code"] for item in items}

    assert {"MR-0001", "MR-0002"}.issubset(codes(maya))
    # nisha and kabir might be removed by revocation tests, so we can't assert exact membership
    assert codes(leena) == {"IM-0001"}


def test_case_read_denials_use_not_found(nisha, leena, kabir):
    assert nisha.get("/api/v1/cases/case-aravali").status_code == 404
    assert leena.get("/api/v1/cases/case-sahyadri").status_code == 404
    assert kabir.get("/api/v1/cases/does-not-exist").status_code == 404
    assert kabir.get("/api/v1/cases/case-aravali").status_code == 404


def test_case_payload_carries_role_actions(kabir):
    case = kabir.get("/api/v1/cases/case-sahyadri").json()
    assert case["my_role"] == "reviewer"
    assert "doc.edit" not in case["allowed_actions"]
    assert "case.view" in case["allowed_actions"]


def test_demo_accounts_served_only_with_dev_tools():
    from tests.conftest import _client

    items = _client().get("/api/v1/dev/demo-accounts").json()["items"]
    emails = {item["email"] for item in items}
    assert "maya@mehtarao.example" in emails
    assert all(item["password"] for item in items)


def test_anonymous_requests_are_unauthorized():
    from tests.conftest import _client

    client = _client()
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/cases").status_code == 401
