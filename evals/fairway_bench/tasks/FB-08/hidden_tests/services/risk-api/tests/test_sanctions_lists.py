import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize("list_name", ["OFAC SDN", "EU", "UK OFSI", "UN"])
def test_known_lists_are_accepted(
    client: TestClient, vessel: dict[str, object], list_name: str
) -> None:
    response = client.post(
        "/vessels/9074729/sanctions-hits", json={"list_name": list_name, "listed_on": "2026-01-01"}
    )
    assert response.status_code == 201
    assert response.json()["list_name"] == list_name


def test_unknown_list_is_rejected(client: TestClient, vessel: dict[str, object]) -> None:
    response = client.post(
        "/vessels/9074729/sanctions-hits", json={"list_name": "My List", "listed_on": "2026-01-01"}
    )
    assert response.status_code == 422
