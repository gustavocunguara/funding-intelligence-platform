import os
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401
from app.core.rate_limit import login_limiter
from app.db.base import Base
from app.db.session import get_db
from app.main import app

TEST_DB_URL = os.environ.get(
    "FIP_TEST_DATABASE_URL", "postgresql+psycopg://fip:fip@localhost:5432/fip_test"
)
engine = create_engine(TEST_DB_URL)
TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def _schema() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    yield
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} CASCADE"))
    login_limiter.reset()


@pytest.fixture
def db() -> Iterator[Session]:
    with TestingSession() as s:
        yield s


def _override_db() -> Iterator[Session]:
    with TestingSession() as s:
        yield s


app.dependency_overrides[get_db] = _override_db


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def register(
    client: TestClient,
    email: str,
    org: str | None = "Org",
    password: str = "senha-segura-123",
    invite: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"email": email, "password": password, "full_name": "Teste"}
    if org:
        payload["organization_name"] = org
    if invite:
        payload["invitation_token"] = invite
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


@pytest.fixture
def make_user() -> Callable[..., tuple[TestClient, str]]:
    """Return (authenticated client, organization id) for a fresh user + org."""

    def _make(email: str, org: str = "Org") -> tuple[TestClient, str]:
        c = TestClient(app)
        me = register(c, email, org)
        return c, me["memberships"][0]["organization_id"]

    return _make


@pytest.fixture
def superuser_client() -> TestClient:
    from app.core.security import hash_password
    from app.models import User

    with TestingSession() as s:
        s.add(
            User(
                email="root@x.org",
                full_name="Root",
                password_hash=hash_password("senha-segura-123"),
                is_superuser=True,
            )
        )
        s.commit()
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"email": "root@x.org", "password": "senha-segura-123"})
    assert r.status_code == 200
    return c
