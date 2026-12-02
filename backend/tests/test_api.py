"""Endpoint tests. Run from the backend folder:  pytest

Each test runs twice: against the sample files, and against an in-memory MongoDB
filled in exactly the layout the team stored in Atlas.
"""
import json
from pathlib import Path

import mongomock
import pytest
from fastapi.testclient import TestClient

from app import main
from app.repository import FixtureRepository, MongoRepository

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
USERS = json.loads((FIXTURES / "recommendations.json").read_text())
PRODUCTS = json.loads((FIXTURES / "products.json").read_text())
DEMO_USER = "AE222HFZDH6BPTYFOUWGGU63YSIQ"
HEAVY_USER = max(USERS, key=lambda u: len(u["rated"]))


def fixture_repo():
    return FixtureRepository()


def mongo_repo():
    client = mongomock.MongoClient()
    client["recommender"].products.insert_many([dict(p) for p in PRODUCTS])
    client["recommender"].recommendations.insert_many([dict(u) for u in USERS])
    return MongoRepository("mongodb://test", client=client)


@pytest.fixture(params=[fixture_repo, mongo_repo], ids=["fixtures", "mongodb"])
def client(request):
    main.app.state.repo = request.param()
    return TestClient(main.app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_recommendations_keep_stored_order(client):
    r = client.get(f"/recommendations/{DEMO_USER}")
    assert r.status_code == 200
    body = r.json()
    stored = next(u for u in USERS if u["_id"] == DEMO_USER)
    assert [p["parent_asin"] for p in body["recommendations"]] == stored["recommendations"]   # $in must not reorder
    assert [p["rank"] for p in body["recommendations"]] == list(range(1, 11))
    assert all(p["title"] for p in body["recommendations"])          # product details joined in
    assert "score" not in body["recommendations"][0]                 # never sent to the page


def test_missing_price_is_null(client):
    body = client.get(f"/recommendations/{DEMO_USER}").json()
    no_price = {p["_id"] for p in PRODUCTS if p["price"] is None}
    for p in body["recommendations"]:
        if p["parent_asin"] in no_price:
            assert p["price"] is None


def test_rated_panel_and_timing(client):
    r = client.get(f"/recommendations/{HEAVY_USER['_id']}")
    body = r.json()
    assert body["rated_total"] == len(HEAVY_USER["rated"])
    assert len(body["rated"]) == min(10, len(HEAVY_USER["rated"]))
    assert body["rated"][0]["title"]
    assert body["db_lookup_ms"] >= 0 and body["server_time_ms"] >= body["db_lookup_ms"]
    assert "X-DB-Time-Ms" in r.headers and "X-Process-Time-Ms" in r.headers


def test_unknown_user_returns_404(client):
    r = client.get("/recommendations/NOT_A_REAL_USER")
    assert r.status_code == 404
    assert r.json() == {"detail": "Unknown user_id"}


def test_old_address_still_works(client):
    r = client.get(f"/api/users/{DEMO_USER}/recommendations")
    assert r.status_code == 200 and len(r.json()["recommendations"]) == 10


def test_product_missing_from_catalog_does_not_break(client):
    repo = main.app.state.repo
    original = repo.get_products
    repo.get_products = lambda ids: {}
    try:
        r = client.get(f"/recommendations/{DEMO_USER}")
        assert r.status_code == 200 and r.json()["recommendations"][0]["title"] is None
    finally:
        repo.get_products = original


def test_sample_users(client):
    ids = client.get("/api/users/sample?limit=3").json()["user_ids"]
    assert len(ids) == 3 and set(ids) <= {u["_id"] for u in USERS}
