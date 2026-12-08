# Weather-Based Daily Planner

Three small JSON microservices (COSC 319 solo project).

| Service | Port | Status |
|---|---|---|
| weather-service | 5001 | done (first draft) |
| user-service | 5002 | done (first draft) |
| planner-service | 5003 | done (first draft) |

## Run the weather service
1. Get a free key at https://openweathermap.org/api
2. `cp .env.example .env` and paste your key in
3. `docker compose up --build`
4. `curl "http://localhost:5001/weather?city=Pittsburgh"`

## Run tests
```
cd weather-service
pip install -r requirements.txt
pytest
```

## Design notes / known issues
(fill in as you go)
