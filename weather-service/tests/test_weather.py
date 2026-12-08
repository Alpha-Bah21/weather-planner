from unittest.mock import MagicMock, patch

import requests
import pytest

from app import build_query, create_app, normalize

SAMPLE = {
    "name": "Pittsburgh",
    "sys": {"country": "US"},
    "main": {"temp": 18.4},
    "weather": [{"main": "Rain"}],
    "wind": {"speed": 5.0},
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-key")
    return create_app().test_client()


def fake_response(status=200, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body or {}
    return r


def test_normalize_shape():
    assert normalize(SAMPLE) == {
        "location": "Pittsburgh, US",
        "tempC": 18,
        "condition": "rain",
        "windKph": 18.0,
    }


def test_missing_city_returns_400(client):
    assert client.get("/weather").status_code == 400


def test_success(client):
    with patch("app.requests.get", return_value=fake_response(200, SAMPLE)):
        res = client.get("/weather?city=Pittsburgh")
    assert res.status_code == 200
    assert res.get_json()["condition"] == "rain"


def test_city_not_found(client):
    with patch("app.requests.get", return_value=fake_response(404)):
        assert client.get("/weather?city=Nowhereville").status_code == 404


def test_provider_down_returns_502(client):
    with patch("app.requests.get", side_effect=requests.ConnectionError):
        assert client.get("/weather?city=Pittsburgh").status_code == 502


def test_missing_api_key_returns_500(monkeypatch):
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    res = create_app().test_client().get("/weather?city=Pittsburgh")
    assert res.status_code == 500


def test_healthz(client):
    assert client.get("/healthz").get_json()["status"] == "ok"


def test_build_query_handles_us_state_codes():
    assert build_query("Pittsburgh, PA") == "Pittsburgh,PA,US"
    assert build_query("  New York , ny ") == "New York,NY,US"


def test_build_query_leaves_other_input_alone():
    assert build_query("Pittsburgh") == "Pittsburgh"
    assert build_query("Paris, FR") == "Paris,FR"
    assert build_query("Pittsburgh,PA,US") == "Pittsburgh,PA,US"


def test_state_style_location_reaches_provider_in_the_right_format(client):
    with patch("app.requests.get", return_value=fake_response(200, SAMPLE)) as mocked:
        res = client.get("/weather?city=Pittsburgh, PA")
    assert res.status_code == 200
    assert mocked.call_args.kwargs["params"]["q"] == "Pittsburgh,PA,US"
