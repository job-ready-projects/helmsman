from fastapi.testclient import TestClient

IMOS = [9074729, 9176187, 9321483, 9395044, 9411111]


def _seed(client: TestClient) -> None:
    for imo in IMOS:
        client.post(
            "/vessels", json={"imo": imo, "name": f"V{imo}", "flag": "NO", "built_year": 2010}
        )


def test_total_count_header_reports_all_vessels(client: TestClient) -> None:
    _seed(client)
    response = client.get("/vessels", params={"limit": 2})
    assert [v["imo"] for v in response.json()] == IMOS[:2]
    assert response.headers["X-Total-Count"] == "5"


def test_offset_pages_through_results(client: TestClient) -> None:
    _seed(client)
    response = client.get("/vessels", params={"limit": 2, "offset": 4})
    assert [v["imo"] for v in response.json()] == IMOS[4:]
    assert response.headers["X-Total-Count"] == "5"


def test_total_count_is_zero_for_empty_fleet(client: TestClient) -> None:
    assert client.get("/vessels").headers["X-Total-Count"] == "0"


def test_total_count_respects_filters(client: TestClient) -> None:
    _seed(client)
    client.post(
        "/vessels", json={"imo": 9500003, "name": "Tango", "flag": "PA", "built_year": 2010}
    )
    response = client.get("/vessels", params={"flag": "PA"})
    assert [v["imo"] for v in response.json()] == [9500003]
    assert response.headers["X-Total-Count"] == "1"
    assert client.get("/vessels", params={"name": "tan"}).headers["X-Total-Count"] == "1"
