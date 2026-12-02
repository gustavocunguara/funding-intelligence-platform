from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.models import Invitation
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


def invite(c: TestClient, org: str, email: str, role: str = "member") -> str:
    r = c.post(
        "/api/organizations/current/invitations",
        headers=h(org),
        json={"email": email, "role": role},
    )
    assert r.status_code == 201, r.text
    token: str = r.json()["token"]
    return token


def test_invitation_flow_and_roles(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org")
    token = invite(owner, org, "M@x.org")
    listed = owner.get("/api/organizations/current/invitations", headers=h(org)).json()
    assert "token" not in listed[0] and "token_hash" not in listed[0]
    member = TestClient(app)
    me = register(member, "m@x.org", org=None, invite=token)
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


def test_existing_user_accepts_with_link(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org", "Org A")
    other, _ = make_user("o2@x.org", "Org B")
    token = invite(owner, org, "o2@x.org")
    # Logging in alone no longer joins: the secret link is required.
    other.post("/api/auth/logout")
    me = other.post(
        "/api/auth/login", json={"email": "o2@x.org", "password": "senha-segura-123"}
    ).json()
    assert {m["organization_name"] for m in me["memberships"]} == {"Org B"}
    r = other.post("/api/auth/accept-invitation", json={"token": token})
    assert r.status_code == 200
    assert {m["organization_name"] for m in r.json()["memberships"]} == {"Org A", "Org B"}
    # Single use.
    assert other.post("/api/auth/accept-invitation", json={"token": token}).status_code == 404


def test_invited_email_without_token_does_not_join(make_user: MakeUser) -> None:
    """Regression: registering with an invited email used to join the org without proof."""
    owner, org = make_user("owner@x.org")
    invite(owner, org, "victim@x.org")
    attacker = TestClient(app)
    me = register(attacker, "victim@x.org", org="Attacker Org")
    assert [m["organization_name"] for m in me["memberships"]] == ["Attacker Org"]
    assert attacker.get("/api/organizations/current", headers=h(org)).status_code == 404


def test_invitation_token_bound_to_email(make_user: MakeUser) -> None:
    owner, org = make_user("owner@x.org")
    token = invite(owner, org, "right@x.org")
    other = TestClient(app)
    r = other.post(
        "/api/auth/register",
        json={
            "email": "wrong@x.org",
            "password": "senha-segura-123",
            "full_name": "Wrong",
            "invitation_token": token,
        },
    )
    assert r.status_code == 422
    # Rolled back: the account was not created.
    assert get_count(owner, org) == 1


def get_count(c: TestClient, org: str) -> int:
    return len(c.get("/api/organizations/current/members", headers=h(org)).json())


def test_expired_and_renewed_invitations(make_user: MakeUser, db: Session) -> None:
    owner, org = make_user("owner@x.org")
    old = invite(owner, org, "late@x.org")
    inv = db.scalar(select(Invitation).where(Invitation.email == "late@x.org"))
    assert inv is not None
    inv.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    late = TestClient(app)
    r = late.post(
        "/api/auth/register",
        json={
            "email": "late@x.org",
            "password": "senha-segura-123",
            "full_name": "Late",
            "invitation_token": old,
        },
    )
    assert r.status_code == 422
    # Renewing issues a new link and invalidates the old one.
    new = invite(owner, org, "late@x.org", role="admin")
    assert new != old
    assert len(owner.get("/api/organizations/current/invitations", headers=h(org)).json()) == 1
    me = register(late, "late@x.org", org=None, invite=new)
    assert me["memberships"][0]["role"] == "admin"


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
    token = invite(owner, org, "ad@x.org", role="admin")
    admin = TestClient(app)
    me = register(admin, "ad@x.org", org=None, invite=token)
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


def test_website_must_be_http_url(make_user: MakeUser) -> None:
    c, org = make_user("web@x.org")
    r = c.patch(
        "/api/organizations/current", headers=h(org), json={"website": "javascript:alert(1)"}
    )
    assert r.status_code == 422
