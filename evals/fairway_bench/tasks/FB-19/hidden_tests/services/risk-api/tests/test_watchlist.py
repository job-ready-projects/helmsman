from fastapi.testclient import TestClient

AS_OF = {"as_of": "2026-06-30"}


def test_watchlist_is_sorted_by_risk(client: TestClient, vessel: dict[str, object]) -> None:
    client.post(
        "/vessels", json={"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 1998}
    )
    assert client.post("/watchlist", json={"imo": 9074729}).status_code == 201
    assert client.post("/watchlist", json={"imo": 9321483, "note": "KM flag"}).status_code == 201

    rows = client.get("/watchlist", params=AS_OF).json()

    assert [(r["imo"], r["band"], r["note"]) for r in rows] == [
        (9321483, "medium", "KM flag"),
        (9074729, "low", ""),
    ]


def test_watching_unknown_vessel_is_404(client: TestClient) -> None:
    assert client.post("/watchlist", json={"imo": 9074729}).status_code == 404


def test_unwatch(client: TestClient, vessel: dict[str, object]) -> None:
    client.post("/watchlist", json={"imo": 9074729})
    assert client.delete("/watchlist/9074729").status_code == 204
    assert client.get("/watchlist").json() == []
    assert client.delete("/watchlist/9074729").status_code == 404


def test_watching_twice_conflicts(client: TestClient, vessel: dict[str, object]) -> None:
    assert client.post("/watchlist", json={"imo": 9074729, "note": "first"}).status_code == 201
    assert client.post("/watchlist", json={"imo": 9074729, "note": "second"}).status_code == 409
    assert [r["note"] for r in client.get("/watchlist").json()] == ["first"]
