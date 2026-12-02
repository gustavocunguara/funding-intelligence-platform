from fastapi.testclient import TestClient

from tests.conftest import register


def test_register_creates_user_org_and_session(client: TestClient) -> None:
    me = register(client, "Ana@Example.org", "Associação Alfa")
    assert me["user"]["email"] == "ana@example.org"
    assert me["memberships"][0]["role"] == "owner"
    assert client.get("/api/auth/me").status_code == 200


def test_register_duplicate_email_conflicts(client: TestClient) -> None:
    register(client, "a@x.org")
    r = client.post(
        "/api/auth/register",
        json={
            "email": "A@x.org",
            "password": "senha-segura-123",
            "full_name": "Bb",
            "organization_name": "YY",
        },
    )
    assert r.status_code == 409


def test_register_requires_org_without_invitation(client: TestClient) -> None:
    r = client.post(
        "/api/auth/register",
        json={"email": "n@x.org", "password": "senha-segura-123", "full_name": "N"},
    )
    assert r.status_code == 422


def test_short_password_rejected(client: TestClient) -> None:
    r = client.post(
        "/api/auth/register",
        json={"email": "s@x.org", "password": "curta", "full_name": "S", "organization_name": "O"},
    )
    assert r.status_code == 422


def test_login_logout_flow(client: TestClient) -> None:
    register(client, "l@x.org")
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    bad = client.post("/api/auth/login", json={"email": "l@x.org", "password": "errada-123456"})
    assert bad.status_code == 401
    ok = client.post("/api/auth/login", json={"email": "L@x.org", "password": "senha-segura-123"})
    assert ok.status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_session_cookie_is_httponly(client: TestClient) -> None:
    r = client.post(
        "/api/auth/register",
        json={
            "email": "c@x.org",
            "password": "senha-segura-123",
            "full_name": "Cc",
            "organization_name": "OO",
        },
    )
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_login_rate_limited(client: TestClient) -> None:
    register(client, "r@x.org")
    codes = [
        client.post("/api/auth/login", json={"email": "r@x.org", "password": "x" * 10}).status_code
        for _ in range(11)
    ]
    assert codes[-1] == 429


def test_tampered_token_rejected(client: TestClient) -> None:
    client.cookies.set("fip_session", "not-a-jwt")
    assert client.get("/api/auth/me").status_code == 401


def test_cross_origin_post_rejected(client: TestClient) -> None:
    body = {"email": "x@x.org", "password": "senha-segura-123"}
    r = client.post("/api/auth/login", json=body, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    # Same host (the normal case behind the proxy) and configured CORS origins are allowed.
    ok = client.post("/api/auth/login", json=body, headers={"Origin": "http://testserver"})
    assert ok.status_code == 401
    cors = client.post("/api/auth/login", json=body, headers={"Origin": "http://localhost:5173"})
    assert cors.status_code == 401


def test_login_rate_limited_per_ip_across_accounts(client: TestClient) -> None:
    codes = [
        client.post(
            "/api/auth/login", json={"email": f"u{i}@x.org", "password": "errada-123456"}
        ).status_code
        for i in range(55)
    ]
    assert codes[0] == 401
    assert codes[-1] == 429


def test_register_rate_limited_per_ip(client: TestClient) -> None:
    codes = [
        client.post(
            "/api/auth/register",
            json={
                "email": f"r{i}@x.org",
                "password": "senha-segura-123",
                "full_name": "Rr",
                "organization_name": "Org",
            },
        ).status_code
        for i in range(12)
    ]
    assert codes[0] == 201
    assert codes[-1] == 429
