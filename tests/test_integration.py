"""End-to-end tests. They call the three REAL running services over HTTP.

Start the stack first (docker compose up --build), then from a folder whose
venv has pytest and requests (for example planner-service):
    python -m pytest ../tests -v

If the services are not running, these tests are skipped.
Weather-dependent checks need a valid OPENWEATHER_API_KEY in .env.
"""
import pytest
import requests

WEATHER = "http://localhost:5001"
USERS = "http://localhost:5002"
PLANNER = "http://localhost:5003"
T = 10


@pytest.fixture(scope="module", autouse=True)
def stack_is_up():
    for name, base in [("weather", WEATHER), ("user", USERS), ("planner", PLANNER)]:
        try:
            requests.get(f"{base}/healthz", timeout=3).raise_for_status()
        except requests.RequestException:
            pytest.skip(f"{name} service is not running at {base}")


def make_user(indoor, activities):
    res = requests.post(
        f"{USERS}/users",
        json={"indoorPreferred": indoor, "activities": activities},
        timeout=T,
    )
    assert res.status_code == 201
    return res.json()["userId"]


def plan(user_id, location="Pittsburgh"):
    return requests.post(
        f"{PLANNER}/plan", json={"userId": user_id, "location": location}, timeout=T
    )


def test_weather_is_normalized():
    res = requests.get(f"{WEATHER}/weather", params={"city": "Pittsburgh"}, timeout=T)
    assert res.status_code == 200
    assert set(res.json()) == {"location", "tempC", "condition", "windKph"}


def test_full_flow_matches_documented_schema():
    uid = make_user(True, ["board_games", "museum"])
    assert requests.get(f"{USERS}/users/{uid}", timeout=T).json()["userId"] == uid

    res = plan(uid, "Pittsburgh, PA")
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"userId", "location", "recommendation"}
    assert body["userId"] == uid
    assert body["location"] == "Pittsburgh, PA"
    assert body["recommendation"].startswith("Try board games")  # indoor pref wins
    assert "indoor preference" in body["recommendation"]


def test_changing_preferences_changes_the_plan():
    uid = make_user(True, ["board_games", "hiking"])
    assert "indoor preference" in plan(uid).json()["recommendation"]

    res = requests.put(
        f"{USERS}/users/{uid}/prefs", json={"indoorPreferred": False}, timeout=T
    )
    assert res.status_code == 200
    assert "outdoor preference" in plan(uid).json()["recommendation"]


def test_unknown_user_is_404():
    assert plan("99999").status_code == 404


def test_unknown_city_is_404():
    uid = make_user(True, ["museum"])
    assert plan(uid, "Zzzzzzville").status_code == 404


def test_missing_fields_is_400():
    res = requests.post(f"{PLANNER}/plan", json={"userId": "1"}, timeout=T)
    assert res.status_code == 400
