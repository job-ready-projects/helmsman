from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from risk_api.db import Base
from risk_api.main import create_app
from tests.conftest import VESSEL

WRITES = [
    ("post", "/vessels", VESSEL),
    ("patch", "/vessels/9074729", {"name": "New Name"}),
    ("delete", "/vessels/9074729", None),
    ("post", "/watchlist", {"imo": 9074729}),
    ("post", "/risk-scores/batch", {"imos": [9074729]}),
]


@pytest.fixture
def anonymous(client: TestClient) -> Iterator[TestClient]:
    """Same app and database as `client`, but without the API key header."""
    with TestClient(client.app) as anon:
        yield anon


@pytest.mark.parametrize(("method", "path", "body"), WRITES)
def test_writes_without_a_key_are_401(
    client: TestClient,
    anonymous: TestClient,
    vessel: dict[str, object],
    method: str,
    path: str,
    body: object,
) -> None:
    response = anonymous.request(method.upper(), path, json=body)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "ApiKey"
    assert client.get("/vessels/9074729").json()["name"] == "Nordic Tern"


def test_wrong_key_is_401(anonymous: TestClient) -> None:
    response = anonymous.post("/vessels", json=VESSEL, headers={"X-API-Key": "nope"})
    assert response.status_code == 401


def test_reads_need_no_key(anonymous: TestClient, vessel: dict[str, object]) -> None:
    assert anonymous.get("/vessels/9074729").status_code == 200
    assert anonymous.get("/vessels/9074729/risk-score").status_code == 200
    assert anonymous.get("/healthz").status_code == 200


def test_key_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FAIRWAY_API_KEY", "from-env")
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with TestClient(create_app(engine)) as c:
        assert c.post("/vessels", json=VESSEL, headers={"X-API-Key": "from-env"}).status_code == 201


def test_writes_are_refused_when_no_key_is_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FAIRWAY_API_KEY", raising=False)
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with TestClient(create_app(engine)) as c:
        assert c.post("/vessels", json=VESSEL, headers={"X-API-Key": ""}).status_code == 503
        assert c.get("/vessels").status_code == 200
