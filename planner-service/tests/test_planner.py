from unittest.mock import MagicMock, patch

import pytest
import requests

from app import create_app, recommend

USER = {"userId": "1", "indoorPreferred": True, "activities": ["board_games", "museum"]}
OUTDOOR_USER = {"userId": "2", "indoorPreferred": False, "activities": ["hiking"]}
RAIN = {"location": "Pittsburgh, US", "tempC": 10, "condition": "rain", "windKph": 10}
CLEAR = {"location": "Pittsburgh, US", "tempC": 22, "condition": "clear", "windKph": 8}


def resp(status=200, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body or {}
    return r


def fake_get(user=None, weather=None, user_status=200, weather_status=200):
    def _get(url, **kwargs):
        if "/users/" in url:
            return resp(user_status, user)
        return resp(weather_status, weather)
    return _get


@pytest.fixture
def client():
    return create_app().test_client()


# --- recommend() rules -------------------------------------------------
def test_rainy_indoor_preference():
    assert recommend(RAIN, USER) == "Try board games (rainy + indoor preference)"


def test_clear_outdoor_preference():
    assert recommend(CLEAR, OUTDOOR_USER) == "Head outside for hiking (clear + outdoor preference)"


def test_bad_weather_overrides_outdoor_preference():
    # Only outdoor activities on file, so fall back to the indoor default.
    assert recommend(RAIN, OUTDOOR_USER).startswith("Visit a museum or play a board game")


def test_indoor_preference_on_nice_day_stays_indoors():
    assert recommend(CLEAR, USER).startswith("Try board games")


def test_extreme_cold_and_wind_are_reported():
    snowy = {"condition": "snow", "tempC": -5, "windKph": 50}
    text = recommend(snowy, USER)
    assert "snowy" in text and "freezing" in text and "windy" in text


def test_no_activities_uses_defaults():
    assert recommend(CLEAR, {"indoorPreferred": False, "activities": []}).startswith("Go for a walk")


MIXED_USER = {
    "indoorPreferred": False,
    "activities": ["board_games", "hiking", "museum"],
}


def test_mixed_activities_outdoor_day_picks_outdoor_activity():
    assert recommend(CLEAR, MIXED_USER) == "Head outside for hiking (clear + outdoor preference)"


def test_mixed_activities_rainy_day_picks_indoor_activity():
    assert recommend(RAIN, MIXED_USER) == "Try board games (rainy + outdoor preference)"


def test_unknown_activities_are_ignored():
    user = {"indoorPreferred": True, "activities": ["pottery", "museum"]}
    assert recommend(CLEAR, user).startswith("Try museum")
    only_unknown = {"indoorPreferred": True, "activities": ["pottery"]}
    assert recommend(CLEAR, only_unknown).startswith("Visit a museum or play a board game")


def test_activity_names_are_made_readable():
    user = {"indoorPreferred": True, "activities": ["video_games"]}
    assert recommend(CLEAR, user).startswith("Try video games")


# --- /plan endpoint ----------------------------------------------------
def test_plan_success(client):
    with patch("app.requests.get", side_effect=fake_get(USER, RAIN)):
        res = client.post("/plan", json={"userId": "1", "location": "Pittsburgh, PA"})
    assert res.status_code == 200
    assert res.get_json() == {
        "userId": "1",
        "location": "Pittsburgh, PA",
        "recommendation": "Try board games (rainy + indoor preference)",
    }


def test_plan_missing_fields(client):
    assert client.post("/plan", json={"userId": "1"}).status_code == 400
    assert client.post("/plan", json={"location": "Pittsburgh"}).status_code == 400
    assert client.post("/plan", data="nope").status_code == 400


def test_plan_unknown_user(client):
    with patch("app.requests.get", side_effect=fake_get(user_status=404)):
        res = client.post("/plan", json={"userId": "9", "location": "Pittsburgh"})
    assert res.status_code == 404


def test_plan_unknown_city(client):
    with patch("app.requests.get", side_effect=fake_get(USER, weather_status=404)):
        res = client.post("/plan", json={"userId": "1", "location": "Zzzzville"})
    assert res.status_code == 404


def test_plan_user_service_down(client):
    with patch("app.requests.get", side_effect=requests.ConnectionError):
        res = client.post("/plan", json={"userId": "1", "location": "Pittsburgh"})
    assert res.status_code == 502


def test_healthz(client):
    assert client.get("/healthz").get_json()["status"] == "ok"
