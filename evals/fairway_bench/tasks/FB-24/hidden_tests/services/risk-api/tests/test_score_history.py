from fastapi.testclient import TestClient


def test_history_has_one_point_per_month_end(client: TestClient, vessel: dict[str, object]) -> None:
    client.post(
        "/vessels/9074729/detentions",
        json={"detained_on": "2026-03-10", "port": "NLRTM", "reason": "MARPOL"},
    )
    points = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2026-01-01", "end": "2026-05-31"}
    ).json()
    assert [p["as_of"] for p in points] == [
        "2026-01-31",
        "2026-02-28",
        "2026-03-31",
        "2026-04-30",
        "2026-05-31",
    ]
    assert [p["score"] for p in points] == [0, 0, 10, 10, 10]


def test_partial_months_are_excluded(client: TestClient, vessel: dict[str, object]) -> None:
    points = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2026-02-15", "end": "2026-04-15"}
    ).json()
    assert [p["as_of"] for p in points] == ["2026-02-28", "2026-03-31"]


def test_leap_year_february(client: TestClient, vessel: dict[str, object]) -> None:
    points = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2028-02-01", "end": "2028-02-29"}
    ).json()
    assert [p["as_of"] for p in points] == ["2028-02-29"]


def test_period_longer_than_36_months_is_rejected(
    client: TestClient, vessel: dict[str, object]
) -> None:
    response = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2020-01-01", "end": "2023-06-30"}
    )
    assert response.status_code == 422


def test_history_across_year_end(client: TestClient, vessel: dict[str, object]) -> None:
    points = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2025-11-01", "end": "2026-01-31"}
    ).json()
    assert [p["as_of"] for p in points] == ["2025-11-30", "2025-12-31", "2026-01-31"]


def test_start_after_end_is_rejected(client: TestClient, vessel: dict[str, object]) -> None:
    response = client.get(
        "/vessels/9074729/risk-score/history", params={"start": "2026-06-01", "end": "2026-01-01"}
    )
    assert response.status_code == 422
