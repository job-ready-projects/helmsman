from fastapi.testclient import TestClient


def test_band_counts(client: TestClient, vessel: dict[str, object]) -> None:
    for imo, flag, built in ((9321483, "KM", 1998), (9176187, "KM", 1990), (9395044, "DK", 2020)):
        client.post("/vessels", json={"imo": imo, "name": "x", "flag": flag, "built_year": built})
    counts = client.get("/stats/bands", params={"as_of": "2026-06-30"}).json()
    assert counts["low"] == 2
    assert counts["medium"] == 2
