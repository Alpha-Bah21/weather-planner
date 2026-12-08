"""Weather Service: fetches current weather from OpenWeatherMap and
normalizes it into a small, stable JSON shape."""
import os

import requests
from flask import Flask, jsonify, request

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"
TIMEOUT_SECONDS = 5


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
                params={"q": city, "units": "metric", "appid": api_key},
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
