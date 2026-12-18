from fastapi.testclient import TestClient


def _add(client: TestClient, imo: int, name: str, flag: str = "NO") -> None:
    response = client.post(
        "/vessels", json={"imo": imo, "name": name, "flag": flag, "built_year": 2010}
    )
    assert response.status_code == 201


def test_search_by_name_is_case_insensitive_substring(client: TestClient) -> None:
    _add(client, 9074729, "Nordic Tern")
    _add(client, 9321483, "Moroni Star")
    _add(client, 9176187, "Northern Star", flag="PA")

    names = [v["name"] for v in client.get("/vessels", params={"name": "STAR"}).json()]
    assert names == ["Northern Star", "Moroni Star"]


def test_name_and_flag_filters_combine(client: TestClient) -> None:
    _add(client, 9321483, "Moroni Star", flag="KM")
    _add(client, 9176187, "Northern Star", flag="PA")
    result = client.get("/vessels", params={"name": "star", "flag": "pa"}).json()
    assert [v["imo"] for v in result] == [9176187]


def test_search_term_must_have_two_characters(client: TestClient) -> None:
    assert client.get("/vessels", params={"name": "s"}).status_code == 422
