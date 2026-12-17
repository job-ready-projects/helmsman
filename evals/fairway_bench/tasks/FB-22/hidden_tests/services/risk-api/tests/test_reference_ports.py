from fastapi.testclient import TestClient


def test_high_risk_port_list_is_sorted(client: TestClient) -> None:
    ports = client.get("/reference/ports/high-risk").json()
    assert ports == sorted(ports)
    assert "IRBND" in ports


def test_port_lookup(client: TestClient) -> None:
    assert client.get("/reference/ports/IRBND").json() == {"locode": "IRBND", "high_risk": True}
    assert client.get("/reference/ports/NLRTM").json() == {"locode": "NLRTM", "high_risk": False}


def test_port_lookup_normalises_case(client: TestClient) -> None:
    assert client.get("/reference/ports/irbnd").json() == {"locode": "IRBND", "high_risk": True}


def test_port_lookup_rejects_malformed_codes(client: TestClient) -> None:
    for bad in ("IRB", "IRBNDX", "12345"):
        assert client.get(f"/reference/ports/{bad}").status_code == 422
