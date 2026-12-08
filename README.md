# Weather-Based Daily Planner

COSC 319 solo project: three small Python/Flask microservices that exchange
JSON. The Planner combines a user's preferences with live weather to suggest
what to do today.

```
            POST /plan
 client ───────────────▶ Planner (5003)
                           │        │
          GET /users/{id}  │        │  GET /weather?city=...
                           ▼        ▼
                  User Service    Weather Service ──▶ OpenWeatherMap
                      (5002)          (5001)
```

| Service | Port | Job |
|---|---|---|
| weather-service | 5001 | Calls OpenWeatherMap, returns normalized `{location, tempC, condition, windKph}` |
| user-service | 5002 | Stores/updates `{userId, indoorPreferred, activities}` (in memory) |
| planner-service | 5003 | Fetches both, applies rules, returns `{userId, location, recommendation}` |

Full request/response docs with examples: [`openapi.yaml`](openapi.yaml)
(paste it into https://editor.swagger.io to browse it).

## Setup

1. Get a free API key at https://openweathermap.org/api
2. Copy `.env.example` to `.env` and put the key in (never commit `.env`).

### Option A: Docker (recommended)
```
docker compose up --build
```
Services are then on ports 5001, 5002, 5003. Stop with `docker compose down`.

### Option B: manual (one terminal per service)
For each service folder: create a venv, activate it, then
`python -m pip install -r requirements.txt` and `python app.py`.
The Weather Service needs `OPENWEATHER_API_KEY` set in its terminal first.
The Planner finds the others at `localhost:5001` and `localhost:5002`
(override with the `WEATHER_URL` and `USER_URL` environment variables).

## Try it
```
# create a user
curl -X POST localhost:5002/users -H "Content-Type: application/json" \
  -d '{"indoorPreferred": true, "activities": ["board_games","museum"]}'
# ask for a plan
curl -X POST localhost:5003/plan -H "Content-Type: application/json" \
  -d '{"userId": "1", "location": "Pittsburgh"}'
```
(On Windows PowerShell use `Invoke-RestMethod` instead; see the OpenAPI examples for the JSON bodies.)

## Tests
- Unit tests per service (external calls mocked): run `python -m pytest` inside each service folder.
- End-to-end tests against the running stack: start Docker, then from a
  service folder with its venv active run `python -m pytest ../tests -v`.

## Design notes
- **Why separate services:** each has one job and one data source, so they can be built, tested, and replaced independently, and the Planner only needs their JSON contracts.
- **Own schema for weather:** the Weather Service converts OpenWeatherMap's large response into four fields, so the rest of the system doesn't depend on the provider's format.
- **Rules live in one pure function** (`recommend` in the Planner): weather + preferences in, text out. Bad weather (rain, drizzle, thunderstorm, snow, below 0 C, above 35 C, wind over 40 km/h) or an indoor preference sends the user indoors; the suggestion is the first of their activities that is on the known indoor (or outdoor) list, with a default if none match.
- **Errors are passed along clearly:** 400 for bad input, 404 for unknown user/city, 502 when a downstream service or the weather provider is unreachable. Every outbound call has a 5-second timeout.
- **Health checks:** each service has `GET /healthz`.

## Known issues / limitations
- User data is in memory, so it is lost when the User Service restarts.
- No authentication.
- Only current weather (no forecast).
- The indoor/outdoor activity lists are fixed in code; unknown activities are ignored.
- The location string is passed straight to OpenWeatherMap, so ambiguous names (e.g. "Springfield") may resolve to an unexpected city.
