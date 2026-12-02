from collections.abc import Callable

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import register

MakeUser = Callable[..., tuple[TestClient, str]]


def h(org_id: str) -> dict[str, str]:
    return {"X-Organization-Id": org_id}


def test_update_profile(make_user: MakeUser) -> None:
    c, org = make_user("o@x.org")
    r = c.patch(
        "/api/organizations/current",
        headers=h(org),
        json={"country": "MZ", "org_type": "ngo", "sectors": ["health", "education"]},
    )
    assert r.status_code == 200
    assert r.json()["sectors"] == ["education", "health"]


def test_invalid_sector_rejected(make_user: MakeUser) -> None:
    c, org = make_user("o@x.org")
    r = c.patch("/api/organizations/current", headers=h(org), json={"sectors": ["piracy"]})
    assert r.status_code == 422


def test_missing_header_is_400(make_user: MakeUser) -> None:
    c, _ = make_user("o@x.org")
    assert c.get("/api/organizations/current").status_code == 400


def test_tenant_isolation(make_user: MakeUser) -> None:
    a, org_a = make_user("a@x.org", "Org A")
    b, org_b = make_user("b@x.org", "Org B")
    # B cannot read, edit, list members or invite in A's organization.
    assert b.get("/api/organizations/current", headers=h(org_a)).status_code == 404
    assert (
        b.patch("/api/organizations/current", headers=h(org_a), json={"name": "pwn"}).status_code
        == 404
    )
    assert b.get("/api/organizations/current/members", headers=h(org_a)).status_code == 404
    assert (
        b.post(
            "/api/organizations/current/invitations", headers=h(org_a), json={"email": "z@x.org"}
        ).status_code
        == 404
    )
    assert a.get("/api/organizations/current", headers=h(org_a)).json()["name"] == "Org A"


def test_invitation_flow_and_roles(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org")
    r = owner.post(
        "/api/organizations/current/invitations", headers=h(org), json={"email": "M@x.org"}
    )
    assert r.status_code == 201
    member = TestClient(app)
    me = register(member, "m@x.org", org=None)
    assert me["memberships"][0]["organization_id"] == org
    assert me["memberships"][0]["role"] == "member"
    # Members cannot edit profile or invite.
    assert (
        member.patch("/api/organizations/current", headers=h(org), json={"name": "X"}).status_code
        == 403
    )
    assert (
        member.post(
            "/api/organizations/current/invitations", headers=h(org), json={"email": "q@x.org"}
        ).status_code
        == 403
    )
    members = owner.get("/api/organizations/current/members", headers=h(org)).json()
    assert {m["email"] for m in members} == {"owner@x.org", "m@x.org"}


def test_existing_user_joins_on_login(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org", "Org A")
    other, _ = make_user("o2@x.org", "Org B")
    owner.post("/api/organizations/current/invitations", headers=h(org), json={"email": "o2@x.org"})
    other.post("/api/auth/logout")
    me = other.post(
        "/api/auth/login", json={"email": "o2@x.org", "password": "senha-segura-123"}
    ).json()
    assert {m["organization_name"] for m in me["memberships"]} == {"Org A", "Org B"}


def test_last_owner_cannot_leave_or_be_demoted(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org")
    uid = owner.get("/api/auth/me").json()["user"]["id"]
    assert (
        owner.delete(f"/api/organizations/current/members/{uid}", headers=h(org)).status_code == 409
    )
    r = owner.patch(
        f"/api/organizations/current/members/{uid}", headers=h(org), json={"role": "member"}
    )
    assert r.status_code == 409


def test_admin_cannot_promote_to_owner(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org")
    owner.post(
        "/api/organizations/current/invitations",
        headers=h(org),
        json={"email": "ad@x.org", "role": "admin"},
    )
    admin = TestClient(app)
    me = register(admin, "ad@x.org", org=None)
    uid = me["user"]["id"]
    r = admin.patch(
        f"/api/organizations/current/members/{uid}", headers=h(org), json={"role": "owner"}
    )
    assert r.status_code == 403


def test_taxonomy_public(client: TestClient) -> None:
    assert "health" in client.get("/api/taxonomy").json()["sectors"]


def test_website_can_be_cleared_but_name_cannot(make_user: MakeUser) -> None:
    c, org = make_user("w@x.org")
    c.patch("/api/organizations/current", headers=h(org), json={"website": "https://a.org"})
    r = c.patch("/api/organizations/current", headers=h(org), json={"website": None, "name": None})
    assert r.status_code == 200
    assert r.json()["website"] is None and r.json()["name"] == "Org"
