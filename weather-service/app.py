"""Weather Service: fetches current weather from OpenWeatherMap and
normalizes it into a small, stable JSON shape."""
import os

import requests
from flask import Flask, jsonify, request

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"
TIMEOUT_SECONDS = 5

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS",
    "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV",
    "WI", "WY", "DC",
}


def build_query(city):
    """Turn user input like 'Pittsburgh, PA' into OpenWeatherMap's
    'Pittsburgh,PA,US' form. A two-letter second part that is a US state
    code is treated as a state; anything else is passed through with
    spaces around commas removed (e.g. 'Paris, FR' -> 'Paris,FR')."""
    parts = [p.strip() for p in city.split(",") if p.strip()]
    if len(parts) == 2 and parts[1].upper() in US_STATES:
        return f"{parts[0]},{parts[1].upper()},US"
    return ",".join(parts)


def create_app():
    app = Flask(__name__)

    @app.get("/healthz")
    def healthz():
        return jsonify({"status": "ok", "service": "weather"})

    @app.get("/weather")
    def weather():
        city = request.args.get("city", "").strip()
        if not city:
            return jsonify({"error": "Query parameter 'city' is required"}), 400

        api_key = os.environ.get("OPENWEATHER_API_KEY")
        if not api_key:
            return jsonify({"error": "Server is missing OPENWEATHER_API_KEY"}), 500

        try:
            resp = requests.get(
                OWM_URL,
                params={"q": build_query(city), "units": "metric", "appid": api_key},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            return jsonify({"error": "Weather provider unreachable"}), 502

        if resp.status_code == 404:
            return jsonify({"error": f"City '{city}' not found"}), 404
        if resp.status_code != 200:
            return jsonify({"error": "Weather provider error"}), 502

        return jsonify(normalize(resp.json()))

    return app


def normalize(raw):
    """Map the provider's response to our own schema."""
    name = raw.get("name", "")
    country = raw.get("sys", {}).get("country", "")
    conditions = raw.get("weather") or [{}]
    return {
        "location": f"{name}, {country}".strip(", "),
        "tempC": round(raw.get("main", {}).get("temp", 0)),
        "condition": conditions[0].get("main", "unknown").lower(),
        "windKph": round(raw.get("wind", {}).get("speed", 0) * 3.6, 1),
    }


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
