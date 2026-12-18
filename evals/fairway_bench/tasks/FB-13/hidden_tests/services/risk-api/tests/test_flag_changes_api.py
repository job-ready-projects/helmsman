from fastapi.testclient import TestClient


def _reflag(client: TestClient, day: str, old: str, new: str) -> int:
    response = client.post(
        "/vessels/9074729/flag-changes",
        json={"changed_on": day, "from_flag": old, "to_flag": new},
    )
    status: int = response.status_code
    return status


def test_flag_changes_are_listed_in_date_order(
    client: TestClient, vessel: dict[str, object]
) -> None:
    assert _reflag(client, "2026-02-01", "pa", "km") == 201
    assert _reflag(client, "2025-09-01", "NO", "PA") == 201
    changes = client.get("/vessels/9074729/flag-changes").json()
    assert [(c["changed_on"], c["from_flag"], c["to_flag"]) for c in changes] == [
        ("2025-09-01", "NO", "PA"),
        ("2026-02-01", "PA", "KM"),
    ]


def test_flag_hopping_adds_ten_points(client: TestClient, vessel: dict[str, object]) -> None:
    _reflag(client, "2025-09-01", "NO", "PA")
    _reflag(client, "2026-02-01", "PA", "NO")
    body = client.get("/vessels/9074729/risk-score", params={"as_of": "2026-06-30"}).json()
    points = {f["name"]: f["points"] for f in body["factors"]}
    assert points["flag_changes"] == 10
    assert body["score"] == 10


def test_invalid_flag_code_is_rejected(client: TestClient, vessel: dict[str, object]) -> None:
    assert _reflag(client, "2026-02-01", "NO", "Norway") == 422
