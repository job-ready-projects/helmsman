from fastapi.testclient import TestClient


def test_delete_port_call(client: TestClient, vessel: dict[str, object]) -> None:
    call = client.post(
        "/vessels/9074729/port-calls", json={"port": "IRBND", "arrived_on": "2026-05-01"}
    ).json()
    assert client.delete(f"/vessels/9074729/port-calls/{call['id']}").status_code == 204
    assert client.get("/vessels/9074729/port-calls").json() == []


def test_delete_unknown_port_call_is_404(client: TestClient, vessel: dict[str, object]) -> None:
    assert client.delete("/vessels/9074729/port-calls/999").status_code == 404


def test_deleting_a_port_call_lowers_the_score(
    client: TestClient, vessel: dict[str, object]
) -> None:
    call = client.post(
        "/vessels/9074729/port-calls", json={"port": "IRBND", "arrived_on": "2026-05-01"}
    ).json()
    params = {"as_of": "2026-06-30"}
    assert client.get("/vessels/9074729/risk-score", params=params).json()["score"] == 3
    client.delete(f"/vessels/9074729/port-calls/{call['id']}")
    assert client.get("/vessels/9074729/risk-score", params=params).json()["score"] == 0


def test_cannot_delete_another_vessels_port_call(
    client: TestClient, vessel: dict[str, object]
) -> None:
    client.post(
        "/vessels", json={"imo": 9321483, "name": "Moroni Star", "flag": "KM", "built_year": 1998}
    )
    other = client.post(
        "/vessels/9321483/port-calls", json={"port": "IRBND", "arrived_on": "2026-05-01"}
    ).json()

    response = client.delete(f"/vessels/9074729/port-calls/{other['id']}")

    assert response.status_code == 404
    assert [c["id"] for c in client.get("/vessels/9321483/port-calls").json()] == [other["id"]]
