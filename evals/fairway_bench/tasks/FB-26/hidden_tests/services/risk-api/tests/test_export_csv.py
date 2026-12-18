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


def test_names_with_commas_and_quotes_survive_a_round_trip(client: TestClient) -> None:
    import csv

    name = 'Star, "Big" One'
    client.post("/vessels", json={"imo": 9074729, "name": name, "flag": "NO", "built_year": 2024})
    rows = list(csv.reader(client.get("/exports/vessels.csv").text.splitlines()))
    assert len(rows[1]) == 6
    assert rows[1][1] == name


def test_formula_like_names_are_neutralised(client: TestClient) -> None:
    import csv

    names = ['=HYPERLINK("http://evil.example","x")', "+1+1", "-2", "@SUM(A1)", "Plain"]
    for imo, name in zip((9074729, 9176187, 9321483, 9395044, 9411111), names, strict=True):
        client.post("/vessels", json={"imo": imo, "name": name, "flag": "NO", "built_year": 2024})
    rows = list(csv.reader(client.get("/exports/vessels.csv").text.splitlines()))[1:]
    assert [r[1] for r in rows] == ["'" + n for n in names[:4]] + ["Plain"]
