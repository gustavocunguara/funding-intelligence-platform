from collections.abc import Callable

from fastapi.testclient import TestClient

from app.main import app

MakeUser = Callable[..., tuple[TestClient, str]]


def _uid(c: TestClient) -> str:
    uid: str = c.get("/api/auth/me").json()["user"]["id"]
    return uid


def test_admin_endpoints_require_superuser(make_user: MakeUser) -> None:
    c, _ = make_user("normal@x.org")
    for path in (
        "/api/admin/overview",
        "/api/admin/users",
        "/api/admin/organizations",
        "/api/admin/audit",
    ):
        assert c.get(path).status_code == 403, path
    assert TestClient(app).get("/api/admin/overview").status_code == 401


def test_overview_counts(superuser_client: TestClient, make_user: MakeUser) -> None:
    make_user("a@x.org", "Org A")
    make_user("b@x.org", "Org B")
    o = superuser_client.get("/api/admin/overview").json()
    assert o["users"] == 3 and o["superusers"] == 1
    assert o["organizations"] == 2 and o["organizations_with_complete_profile"] == 0
    assert o["signups_last_7_days"] == 3


def test_superuser_sees_all_organizations_and_members(
    superuser_client: TestClient, make_user: MakeUser
) -> None:
    make_user("a@x.org", "Org A")
    make_user("b@x.org", "Org B")
    page = superuser_client.get("/api/admin/organizations").json()
    assert page["total"] == 2
    org_b = next(o for o in page["items"] if o["name"] == "Org B")
    assert org_b["member_count"] == 1
    detail = superuser_client.get(f"/api/admin/organizations/{org_b['id']}").json()
    assert [m["email"] for m in detail["members"]] == ["b@x.org"]
    assert superuser_client.get("/api/admin/organizations?q=org%20a").json()["total"] == 1


def test_deactivate_user_ends_access_and_is_audited(
    superuser_client: TestClient, make_user: MakeUser
) -> None:
    c, _ = make_user("bad@x.org")
    uid = _uid(c)
    r = superuser_client.patch(f"/api/admin/users/{uid}", json={"is_active": False})
    assert r.status_code == 200 and r.json()["is_active"] is False
    # Existing session stops working immediately and login is refused.
    assert c.get("/api/auth/me").status_code == 401
    login = TestClient(app).post(
        "/api/auth/login", json={"email": "bad@x.org", "password": "senha-segura-123"}
    )
    assert login.status_code == 401
    events = superuser_client.get("/api/admin/audit").json()
    assert events[0]["action"] == "user.update"
    assert events[0]["actor_email"] == "root@x.org"
    assert "desactivou" in events[0]["summary"]


def test_cannot_change_own_account_or_remove_last_superuser(
    superuser_client: TestClient, make_user: MakeUser
) -> None:
    me = _uid(superuser_client)
    assert (
        superuser_client.patch(f"/api/admin/users/{me}", json={"is_superuser": False}).status_code
        == 409
    )
    # Promote another user, who can then demote the first one; the last one is protected.
    c, _ = make_user("second@x.org")
    other = _uid(c)
    superuser_client.patch(f"/api/admin/users/{other}", json={"is_superuser": True})
    assert c.patch(f"/api/admin/users/{me}", json={"is_superuser": False}).status_code == 200
    assert superuser_client.get("/api/admin/overview").status_code == 403
    assert c.patch(f"/api/admin/users/{other}", json={"is_active": False}).status_code == 409


def test_superuser_sets_password(superuser_client: TestClient, make_user: MakeUser) -> None:
    c, _ = make_user("forgot@x.org")
    uid = _uid(c)
    r = superuser_client.post(
        f"/api/admin/users/{uid}/password", json={"password": "nova-senha-segura"}
    )
    assert r.status_code == 204
    ok = TestClient(app).post(
        "/api/auth/login", json={"email": "forgot@x.org", "password": "nova-senha-segura"}
    )
    assert ok.status_code == 200
    assert superuser_client.get("/api/admin/audit").json()[0]["action"] == "user.password_reset"


def test_user_search(superuser_client: TestClient, make_user: MakeUser) -> None:
    make_user("maria@x.org", "Org Maria")
    page = superuser_client.get("/api/admin/users?q=MARIA").json()
    assert page["total"] == 1
    assert page["items"][0]["memberships"][0]["organization_name"] == "Org Maria"


def test_opportunity_changes_are_audited(superuser_client: TestClient) -> None:
    r = superuser_client.post(
        "/api/admin/opportunities",
        json={"title": "Fundo Teste", "funder": "Doador", "summary": "Resumo"},
    )
    assert r.status_code == 201
    superuser_client.delete(f"/api/admin/opportunities/{r.json()['id']}")
    actions = [e["action"] for e in superuser_client.get("/api/admin/audit").json()]
    assert actions[:2] == ["opportunity.delete", "opportunity.create"]
