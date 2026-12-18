from fastapi.testclient import TestClient


def test_band_counts(client: TestClient, vessel: dict[str, object]) -> None:
    for imo, flag, built in ((9321483, "KM", 1998), (9176187, "KM", 1990), (9395044, "DK", 2020)):
        client.post("/vessels", json={"imo": imo, "name": "x", "flag": flag, "built_year": built})
    counts = client.get("/stats/bands", params={"as_of": "2026-06-30"}).json()
    assert counts["low"] == 2
    assert counts["medium"] == 2


def test_every_band_is_present_even_when_empty(client: TestClient) -> None:
    counts = client.get("/stats/bands").json()
    assert list(counts.items()) == [("low", 0), ("medium", 0), ("high", 0), ("critical", 0)]
