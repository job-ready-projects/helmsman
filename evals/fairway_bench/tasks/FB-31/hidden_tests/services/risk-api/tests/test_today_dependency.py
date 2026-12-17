from collections.abc import Iterator
from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from risk_api.api.deps import get_today

PINNED = date(2026, 1, 15)


@pytest.fixture
def pinned(client: TestClient) -> Iterator[TestClient]:
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[get_today] = lambda: PINNED
    client.post(
        "/vessels", json={"imo": 9074729, "name": "Nordic Tern", "flag": "NO", "built_year": 2024}
    )
    client.post(
        "/vessels/9074729/sanctions-hits", json={"list_name": "EU", "listed_on": "2026-03-01"}
    )
    yield client
    app.dependency_overrides.clear()


def test_risk_score_defaults_to_today(pinned: TestClient) -> None:
    body = pinned.get("/vessels/9074729/risk-score").json()
    assert body["as_of"] == "2026-01-15"
    assert body["band"] == "low"  # the March listing is in the future on the pinned day


def test_batch_defaults_to_today(pinned: TestClient) -> None:
    body = pinned.post("/risk-scores/batch", json={"imos": [9074729]}).json()
    assert body["scores"][0]["as_of"] == "2026-01-15"


def test_other_endpoints_default_to_today(pinned: TestClient) -> None:
    pinned.post("/watchlist", json={"imo": 9074729})
    assert pinned.get("/watchlist").json()[0]["band"] == "low"
    assert pinned.get("/stats/bands").json()["critical"] == 0
    assert pinned.get("/exports/vessels.csv").text.splitlines()[1].endswith(",low")


def test_today_is_a_date() -> None:
    assert isinstance(get_today(), date)
