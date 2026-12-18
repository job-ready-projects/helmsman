from fastapi.testclient import TestClient


def test_export_lists_every_vessel_with_its_score(
    client: TestClient, vessel: dict[str, object]
) -> None:
    client.post(
        "/vessels", json={"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 1998}
    )
    response = client.get("/exports/vessels.csv", params={"as_of": "2026-06-30"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "vessels.csv" in response.headers["content-disposition"]
    assert response.text.splitlines() == [
        "imo,name,flag,built_year,score,band",
        "9074729,Nordic Tern,NO,2024,0,low",
        "9321483,Moroni Star,KM,1998,45,medium",
    ]


def test_export_of_empty_fleet_has_only_a_header(client: TestClient) -> None:
    assert client.get("/exports/vessels.csv").text == "imo,name,flag,built_year,score,band\r\n"
