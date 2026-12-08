"""User Preference Service: stores and retrieves each user's activity
preferences. Data is kept in memory (resets when the service restarts)."""
import threading

from flask import Flask, jsonify, request


def validate_prefs(body, require_all=True):
    """Return (clean_prefs, error_message). error_message is None if valid."""
    if not isinstance(body, dict):
        return None, "Request body must be a JSON object"

    clean = {}
    if "indoorPreferred" in body:
        if not isinstance(body["indoorPreferred"], bool):
            return None, "'indoorPreferred' must be true or false"
        clean["indoorPreferred"] = body["indoorPreferred"]
    elif require_all:
        return None, "'indoorPreferred' is required"

    if "activities" in body:
        acts = body["activities"]
        if not isinstance(acts, list) or not all(isinstance(a, str) for a in acts):
            return None, "'activities' must be a list of strings"
        clean["activities"] = acts
    elif require_all:
        return None, "'activities' is required"

    return clean, None


def create_app():
    app = Flask(__name__)
    users = {}
    lock = threading.Lock()
    counter = {"next": 1}

    @app.get("/healthz")
    def healthz():
        return jsonify({"status": "ok", "service": "user"})

    @app.post("/users")
    def create_user():
        body = request.get_json(silent=True)
        prefs, error = validate_prefs(body)
        if error:
            return jsonify({"error": error}), 400
        with lock:
            user_id = str(counter["next"])
            counter["next"] += 1
            users[user_id] = {"userId": user_id, **prefs}
        return jsonify(users[user_id]), 201

    @app.get("/users/<user_id>")
    def get_user(user_id):
        user = users.get(user_id)
        if user is None:
            return jsonify({"error": f"User '{user_id}' not found"}), 404
        return jsonify(user)

    @app.put("/users/<user_id>/prefs")
    def update_prefs(user_id):
        if user_id not in users:
            return jsonify({"error": f"User '{user_id}' not found"}), 404
        body = request.get_json(silent=True)
        prefs, error = validate_prefs(body, require_all=False)
        if error:
            return jsonify({"error": error}), 400
        if not prefs:
            return jsonify({"error": "Provide 'indoorPreferred' and/or 'activities'"}), 400
        with lock:
            users[user_id].update(prefs)
        return jsonify(users[user_id])

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
