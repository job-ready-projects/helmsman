from fastapi.testclient import TestClient

AS_OF = {"as_of": "2026-06-30"}


def test_clean_vessel_scores_low(client: TestClient, vessel: dict[str, object]) -> None:
    body = client.get("/vessels/9074729/risk-score", params=AS_OF).json()
    assert body["imo"] == 9074729
    assert body["score"] == 0
    assert body["band"] == "low"
    assert body["as_of"] == "2026-06-30"
    assert len(body["factors"]) == 6


def test_history_raises_the_score(client: TestClient) -> None:
    client.post(
        "/vessels", json={"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 1998}
    )
    client.post(
        "/vessels/9321483/detentions",
        json={"detained_on": "2025-11-03", "port": "NLRTM", "reason": "ISM deficiencies"},
    )
    client.post("/vessels/9321483/port-calls", json={"port": "irbnd", "arrived_on": "2026-03-14"})

    body = client.get("/vessels/9321483/risk-score", params=AS_OF).json()

    points = {f["name"]: f["points"] for f in body["factors"]}
    assert points == {
        "flag_state": 25,
        "age": 20,
        "detentions": 10,
        "port_calls": 3,
        "flag_changes": 0,
        "sanctions": 0,
    }
    assert body["score"] == 58
    assert body["band"] == "high"


def test_active_sanctions_hit_is_critical(client: TestClient, vessel: dict[str, object]) -> None:
    client.post(
        "/vessels/9074729/sanctions-hits", json={"list_name": "OFAC SDN", "listed_on": "2026-02-01"}
    )
    body = client.get("/vessels/9074729/risk-score", params=AS_OF).json()
    assert body["score"] == 40
    assert body["band"] == "critical"


def test_score_before_listing_date_ignores_the_hit(
    client: TestClient, vessel: dict[str, object]
) -> None:
    client.post(
        "/vessels/9074729/sanctions-hits", json={"list_name": "OFAC SDN", "listed_on": "2026-02-01"}
    )
    body = client.get("/vessels/9074729/risk-score", params={"as_of": "2026-01-15"}).json()
    assert body["band"] == "low"


def test_risk_score_for_unknown_vessel_is_404(client: TestClient) -> None:
    assert client.get("/vessels/9321483/risk-score").status_code == 404


def test_include_zero_false_drops_empty_factors(client: TestClient) -> None:
    client.post(
        "/vessels", json={"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 2024}
    )
    body = client.get(
        "/vessels/9321483/risk-score", params={**AS_OF, "include_zero": "false"}
    ).json()
    assert [f["name"] for f in body["factors"]] == ["flag_state"]
    assert body["score"] == 25


def test_include_zero_defaults_to_true(client: TestClient, vessel: dict[str, object]) -> None:
    body = client.get("/vessels/9074729/risk-score", params=AS_OF).json()
    assert len(body["factors"]) == 6
