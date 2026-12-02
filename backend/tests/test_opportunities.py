import io
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

MakeUser = Callable[..., tuple[TestClient, str]]
FUTURE = (date.today() + timedelta(days=60)).isoformat()


def h(org_id: str) -> dict[str, str]:
    return {"X-Organization-Id": org_id}


def create_opp(admin: TestClient, **kw: Any) -> str:
    payload = {
        "title": "Fundo Saúde",
        "funder": "Doador X",
        "sectors": ["health"],
        "deadline": FUTURE,
    }
    payload.update(kw)
    r = admin.post("/api/admin/opportunities", json=payload)
    assert r.status_code == 201, r.text
    return r.json()["id"]  # type: ignore[no-any-return]


def setup_org(c: TestClient, org: str, **profile: Any) -> None:
    body = {"country": "MZ", "org_type": "ngo", "sectors": ["health"]} | profile
    assert c.patch("/api/organizations/current", headers=h(org), json=body).status_code == 200


def test_non_superuser_cannot_manage_catalog(make_user: MakeUser) -> None:
    c, _ = make_user("u@x.org")
    assert (
        c.post("/api/admin/opportunities", json={"title": "abc", "funder": "xy"}).status_code == 403
    )
    assert c.get("/api/admin/stats").status_code == 403


def test_list_scores_and_filters(make_user: MakeUser, superuser_client: TestClient) -> None:
    c, org = make_user("u@x.org")
    setup_org(c, org)
    good = create_opp(superuser_client, countries=["MZ"])
    create_opp(superuser_client, title="Só Angola", countries=["AO"])
    create_opp(superuser_client, title="Expirado", deadline="2020-01-01")
    create_opp(superuser_client, title="Rascunho", is_published=False)
    page = c.get("/api/opportunities", headers=h(org)).json()
    assert page["total"] == 1 and page["items"][0]["opportunity"]["id"] == good
    all_open = c.get("/api/opportunities?eligible_only=false", headers=h(org)).json()
    assert {i["opportunity"]["title"] for i in all_open["items"]} == {"Fundo Saúde", "Só Angola"}
    assert (
        c.get("/api/opportunities?q=angola&eligible_only=false", headers=h(org)).json()["total"]
        == 1
    )


def test_unpublished_detail_is_404(make_user: MakeUser, superuser_client: TestClient) -> None:
    c, org = make_user("u@x.org")
    oid = create_opp(superuser_client, is_published=False)
    assert c.get(f"/api/opportunities/{oid}", headers=h(org)).status_code == 404


def test_tracking_is_isolated_between_tenants(
    make_user: MakeUser, superuser_client: TestClient
) -> None:
    a, org_a = make_user("a@x.org", "Org A")
    b, org_b = make_user("b@x.org", "Org B")
    oid = create_opp(superuser_client)
    r = a.put(
        f"/api/opportunities/{oid}/tracking",
        headers=h(org_a),
        json={"status": "preparing", "notes": "segredo da Org A"},
    )
    assert r.status_code == 200
    assert b.get("/api/pipeline", headers=h(org_b)).json() == []
    detail_b = b.get(f"/api/opportunities/{oid}", headers=h(org_b)).json()
    assert detail_b["tracking"] is None
    # B cannot use A's org id to read A's pipeline.
    assert b.get("/api/pipeline", headers=h(org_a)).status_code == 404
    assert b.delete(f"/api/opportunities/{oid}/tracking", headers=h(org_b)).status_code == 404
    pipe_a = a.get("/api/pipeline", headers=h(org_a)).json()
    assert pipe_a[0]["tracking"]["notes"] == "segredo da Org A"


def test_tracking_update_and_delete(make_user: MakeUser, superuser_client: TestClient) -> None:
    c, org = make_user("u@x.org")
    oid = create_opp(superuser_client)
    c.put(f"/api/opportunities/{oid}/tracking", headers=h(org), json={"status": "interested"})
    c.put(f"/api/opportunities/{oid}/tracking", headers=h(org), json={"status": "submitted"})
    assert c.get("/api/pipeline", headers=h(org)).json()[0]["tracking"]["status"] == "submitted"
    assert c.delete(f"/api/opportunities/{oid}/tracking", headers=h(org)).status_code == 204
    assert c.get("/api/pipeline", headers=h(org)).json() == []


def test_dashboard(make_user: MakeUser, superuser_client: TestClient) -> None:
    c, org = make_user("u@x.org")
    setup_org(c, org)
    soon = (date.today() + timedelta(days=10)).isoformat()
    oid = create_opp(superuser_client, deadline=soon)
    create_opp(superuser_client, title="Outro")
    c.put(f"/api/opportunities/{oid}/tracking", headers=h(org), json={"status": "preparing"})
    d = c.get("/api/dashboard", headers=h(org)).json()
    assert d["profile_complete"] is True
    assert d["eligible_opportunities"] == 2
    assert d["closing_soon"][0]["opportunity"]["id"] == oid
    assert d["pipeline_counts"] == {"preparing": 1}


def test_admin_validation_and_update(superuser_client: TestClient) -> None:
    bad = superuser_client.post(
        "/api/admin/opportunities", json={"title": "abc", "funder": "xy", "sectors": ["nope"]}
    )
    assert bad.status_code == 422
    oid = create_opp(superuser_client)
    r = superuser_client.patch(
        f"/api/admin/opportunities/{oid}", json={"amount_max": 5000, "amount_min": 100}
    )
    assert r.status_code == 200 and r.json()["amount_max"] == 5000
    r = superuser_client.patch(f"/api/admin/opportunities/{oid}", json={"amount_min": 9000})
    assert r.status_code == 422
    assert superuser_client.delete(f"/api/admin/opportunities/{oid}").status_code == 204
    assert superuser_client.get("/api/admin/stats").json()["opportunities"] == 0


def test_csv_import(superuser_client: TestClient) -> None:
    csv_text = (
        "title,funder,summary,countries,sectors,eligible_org_types,amount_max,currency,deadline\n"
        f"Bolsa Agro,FAO,Apoio,MZ;ao,agriculture,ngo;cooperative,50000,USD,{FUTURE}\n"
        "X,Doador,,,piracy,,,,\n"
    )
    r = superuser_client.post(
        "/api/admin/opportunities-import",
        files={"file": ("ops.csv", io.BytesIO(csv_text.encode()), "text/csv")},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] == 1 and len(body["errors"]) == 1
    opps = superuser_client.get("/api/admin/opportunities").json()
    assert opps[0]["countries"] == ["AO", "MZ"]
    # Re-importing the same file does not duplicate the catalog.
    again = superuser_client.post(
        "/api/admin/opportunities-import",
        files={"file": ("ops.csv", io.BytesIO(csv_text.encode()), "text/csv")},
    ).json()
    assert again["created"] == 0
    assert any("já existe" in e for e in again["errors"])
    assert superuser_client.get("/api/admin/stats").json()["opportunities"] == 1


def test_demo_dataset_imports_cleanly(db: Session) -> None:
    from pathlib import Path

    from app.services.opportunity_import import import_csv

    content = (Path(__file__).parent.parent / "data" / "demo_opportunities.csv").read_bytes()
    created, errors = import_csv(db, content, None)
    assert errors == []
    assert created == 8
