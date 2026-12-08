"""Planner Service: combines a user's preferences (User Service) with the
current weather (Weather Service) into a daily activity recommendation."""
import os

import requests
from flask import Flask, jsonify, request

WEATHER_URL = os.environ.get("WEATHER_URL", "http://localhost:5001")
USER_URL = os.environ.get("USER_URL", "http://localhost:5002")
TIMEOUT_SECONDS = 5

BAD_OUTDOOR_CONDITIONS = {"rain", "drizzle", "thunderstorm", "snow"}
CONDITION_WORDS = {
    "rain": "rainy",
    "drizzle": "drizzly",
    "thunderstorm": "stormy",
    "snow": "snowy",
    "clear": "clear",
    "clouds": "cloudy",
}
COLD_C, HOT_C, WINDY_KPH = 0, 35, 40

# Activities the planner knows how to place. Anything not listed here is
# ignored when picking a suggestion.
INDOOR_ACTIVITIES = {
    "board_games", "museum", "movies", "cinema", "reading", "cooking",
    "gym", "bowling", "library", "video_games", "shopping", "art_gallery",
    "escape_room", "baking",
}
OUTDOOR_ACTIVITIES = {
    "hiking", "biking", "running", "picnic", "fishing", "camping",
    "kayaking", "soccer", "tennis", "golf", "walking", "swimming",
    "gardening", "skiing",
}


def pick_activity(activities, wanted):
    """Return the first activity in `wanted` (a set), or None."""
    for name in activities:
        if name in wanted:
            return name
    return None


def recommend(weather, prefs):
    """Pure rule-based logic: (weather dict, prefs dict) -> recommendation text."""
    condition = weather.get("condition", "unknown")
    temp = weather.get("tempC", 15)
    wind = weather.get("windKph", 0)

    bad_outdoor = (
        condition in BAD_OUTDOOR_CONDITIONS
        or temp < COLD_C
        or temp > HOT_C
        or wind > WINDY_KPH
    )
    prefers_indoor = prefs.get("indoorPreferred", False)
    go_indoor = bad_outdoor or prefers_indoor

    reasons = [CONDITION_WORDS.get(condition, condition)]
    if temp < COLD_C:
        reasons.append("freezing")
    elif temp > HOT_C:
        reasons.append("very hot")
    if wind > WINDY_KPH:
        reasons.append("windy")
    reasons.append("indoor preference" if prefers_indoor else "outdoor preference")

    activities = prefs.get("activities") or []
    if go_indoor:
        choice = pick_activity(activities, INDOOR_ACTIVITIES)
        text = (
            f"Try {choice.replace('_', ' ')}"
            if choice
            else "Visit a museum or play a board game"
        )
    else:
        choice = pick_activity(activities, OUTDOOR_ACTIVITIES)
        text = (
            f"Head outside for {choice.replace('_', ' ')}"
            if choice
            else "Go for a walk or a hike"
        )

    return f"{text} ({' + '.join(reasons)})"


def create_app():
    app = Flask(__name__)

    @app.get("/healthz")
    def healthz():
        return jsonify({"status": "ok", "service": "planner"})

    @app.post("/plan")
    def plan():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"error": "Request body must be a JSON object"}), 400
        user_id = body.get("userId")
        location = body.get("location")
        if not isinstance(user_id, str) or not user_id.strip():
            return jsonify({"error": "'userId' is required (string)"}), 400
        if not isinstance(location, str) or not location.strip():
            return jsonify({"error": "'location' is required (string)"}), 400

        try:
            user_res = requests.get(f"{USER_URL}/users/{user_id}", timeout=TIMEOUT_SECONDS)
        except requests.RequestException:
            return jsonify({"error": "User service unreachable"}), 502
        if user_res.status_code == 404:
            return jsonify({"error": f"User '{user_id}' not found"}), 404
        if user_res.status_code != 200:
            return jsonify({"error": "User service error"}), 502

        try:
            weather_res = requests.get(
                f"{WEATHER_URL}/weather",
                params={"city": location},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException:
            return jsonify({"error": "Weather service unreachable"}), 502
        if weather_res.status_code == 404:
            return jsonify({"error": f"Location '{location}' not found"}), 404
        if weather_res.status_code != 200:
            return jsonify({"error": "Weather service error"}), 502

        return jsonify(
            {
                "userId": user_id,
                "location": location,
                "recommendation": recommend(weather_res.json(), user_res.json()),
            }
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
