import pytest

from app import create_app

GOOD = {"indoorPreferred": True, "activities": ["board_games", "museum"]}


@pytest.fixture
def client():
    return create_app().test_client()


def test_create_user(client):
    res = client.post("/users", json=GOOD)
    assert res.status_code == 201
    assert res.get_json() == {"userId": "1", **GOOD}


def test_ids_increment(client):
    client.post("/users", json=GOOD)
    assert client.post("/users", json=GOOD).get_json()["userId"] == "2"


def test_create_rejects_missing_fields(client):
    assert client.post("/users", json={"indoorPreferred": True}).status_code == 400


def test_create_rejects_bad_types(client):
    bad = {"indoorPreferred": "yes", "activities": ["museum"]}
    assert client.post("/users", json=bad).status_code == 400


def test_create_rejects_non_json(client):
    assert client.post("/users", data="not json").status_code == 400


def test_get_user(client):
    client.post("/users", json=GOOD)
    res = client.get("/users/1")
    assert res.status_code == 200
    assert res.get_json()["activities"] == ["board_games", "museum"]


def test_get_unknown_user(client):
    assert client.get("/users/99").status_code == 404


def test_update_prefs(client):
    client.post("/users", json=GOOD)
    res = client.put("/users/1/prefs", json={"indoorPreferred": False})
    assert res.status_code == 200
    body = res.get_json()
    assert body["indoorPreferred"] is False
    assert body["activities"] == ["board_games", "museum"]  # untouched


def test_update_unknown_user(client):
    assert client.put("/users/99/prefs", json=GOOD).status_code == 404


def test_update_empty_body(client):
    client.post("/users", json=GOOD)
    assert client.put("/users/1/prefs", json={}).status_code == 400


def test_healthz(client):
    assert client.get("/healthz").get_json()["status"] == "ok"
