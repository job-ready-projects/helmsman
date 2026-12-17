from fastapi.testclient import TestClient

KM_VESSEL = {"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 1998}


def test_batch_scores_keep_request_order(client: TestClient, vessel: dict[str, object]) -> None:
    client.post("/vessels", json=KM_VESSEL)
    body = client.post(
        "/risk-scores/batch", json={"imos": [9321483, 9074729], "as_of": "2026-06-30"}
    ).json()
    assert [s["imo"] for s in body["scores"]] == [9321483, 9074729]
    assert [s["band"] for s in body["scores"]] == ["medium", "low"]
    assert body["not_found"] == []


def test_batch_reports_unknown_vessels(client: TestClient, vessel: dict[str, object]) -> None:
    body = client.post("/risk-scores/batch", json={"imos": [9074729, 9176187]}).json()
    assert [s["imo"] for s in body["scores"]] == [9074729]
    assert body["not_found"] == [9176187]


def test_batch_needs_at_least_one_imo(client: TestClient) -> None:
    assert client.post("/risk-scores/batch", json={"imos": []}).status_code == 422


def test_repeated_imos_are_scored_once(client: TestClient, vessel: dict[str, object]) -> None:
    body = client.post(
        "/risk-scores/batch", json={"imos": [9074729, 9176187, 9074729, 9176187]}
    ).json()
    assert [s["imo"] for s in body["scores"]] == [9074729]
    assert body["not_found"] == [9176187]


def test_batch_is_limited_to_100_imos(client: TestClient, vessel: dict[str, object]) -> None:
    assert client.post("/risk-scores/batch", json={"imos": [9074729] * 100}).status_code == 200
    assert client.post("/risk-scores/batch", json={"imos": [9074729] * 101}).status_code == 422
