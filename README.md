# Dynamic Mocking Gateway

A configuration-driven mock API server. Instead of hardcoding endpoints in
Python, you describe them in a JSON config file — the gateway reads it at
startup and dynamically generates every route, matching rule, and response.

Built to solve a real problem from test automation work: standing up a mock
backend for integration tests usually means writing (and maintaining) a
throwaway Flask/Express app per project. This gateway replaces that with a
single reusable engine driven entirely by config.

## Features

- **Rule-based responses** — match on query params, headers, or request
  body fields; first matching rule wins, with a catch-all default.
- **Sequence / stateful responses** — a route can return a *different*
  response on each successive call (great for simulating flaky services,
  retries, or paginated results) before cycling back to the start.
- **Zero hardcoded routes** — every endpoint is generated from config at
  runtime via a factory function.
- **Fully tested** — rule matching, sequencing, and config validation are
  all covered by the test suite.

## Design patterns used

- **Factory pattern** (`_make_handler` in `app/main.py`) — builds an
  independent request handler for each configured route.
- **Strategy pattern** (`app/matching.py`) — each match condition (query,
  headers, body) is a swappable, composable matching strategy.
- **State machine** — `sequence` routes track an internal call counter per
  route to advance through a fixed set of responses.

## Quickstart

```bash
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Server runs at `http://127.0.0.1:8000`. Try it:

```bash
curl http://127.0.0.1:8000/users/1
curl "http://127.0.0.1:8000/users/1?fail=true"
curl -X POST http://127.0.0.1:8000/orders -H "Content-Type: application/json" -d '{"amount": 50}'
curl http://127.0.0.1:8000/flaky-service   # call 3x to see it cycle: 500, 500, 200
```

## Running tests

```bash
pytest -v
```

## Configuring your own mocks

Edit `config.json` (or point `MOCK_CONFIG_PATH` at your own file). Each
route needs either `rules` or `sequence`:

```json
{
  "path": "/products/{id}",
  "method": "GET",
  "rules": [
    { "match": { "query": { "outofstock": "true" } },
      "response": { "status": 404, "body": { "error": "not found" } } },
    { "match": {},
      "response": { "status": 200, "body": { "id": 1, "name": "Widget" } } }
  ]
}
```

## Docker

```bash
docker build -t mocking-gateway .
docker run -p 8000:8000 mocking-gateway
```

## Project structure

```
app/
  main.py           FastAPI app, route factory, request handling
  matching.py        Strategy-pattern rule matchers
  models.py          Pydantic config schema
  config_loader.py   Loads/validates config.json
tests/
  test_gateway.py     Unit + integration tests
config.json           Example mock route definitions
Dockerfile
.github/workflows/ci.yml   Runs pytest on every push
```
