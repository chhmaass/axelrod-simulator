import json
from collections import OrderedDict
from pathlib import Path
from secrets import token_urlsafe

from axelrod_simulator.config import Config, DEFECTOR, LAYOUTS
from axelrod_simulator.strategies import STRATEGIES
from axelrod_simulator.territory import Territory
from axelrod_simulator.tournament import Tournament

PAGE = Path(__file__).with_name("index.html").read_bytes()
RUNS = OrderedDict()
OPTIONS = {"strategies": list(STRATEGIES), "layouts": LAYOUTS, "defector": DEFECTOR}


def snapshot(run):
    last = run.last
    scores = last.scores if last else run.scores()
    prior = last.prior_grid if last else run.grid
    return {
        "grid": run.grid, "prior": prior, "scores": scores,
        "sources": last.adopted_from if last else None,
        "deferred": sorted(last.deferred) if last else [],
        "number": run.number, "counts": run.counts(),
        "reason": run.end_reason(), "changed": last.changed if last else 0,
    }


def read_settings(environ):
    size = int(environ.get("CONTENT_LENGTH") or 0)
    if not 1 <= size <= 4096:
        raise ValueError("Invalid settings payload.")
    data = json.loads(environ["wsgi.input"].read(size))
    if not isinstance(data, dict):
        raise ValueError("Settings must be an object.")
    return data


def route(environ):
    path, method = environ["PATH_INFO"], environ["REQUEST_METHOD"]
    if method == "GET" and path == "/":
        return "200 OK", "text/html; charset=utf-8", PAGE
    if method == "GET" and path == "/health":
        return respond({"ok": True})
    if method == "GET" and path == "/api/options":
        return respond(OPTIONS)
    if method == "POST" and path == "/api/runs":
        config = Config(**read_settings(environ))
        if config.rounds > 500 or config.limit > 1000:
            raise ValueError("The web version supports up to 500 rounds and 1,000 generations.")
        tournament = Tournament(config)
        for _ in tournament.rounds():
            pass
        run = Territory(config, tournament.payoff_table())
        key = token_urlsafe(24)
        RUNS[key] = run
        if len(RUNS) > 24:
            RUNS.popitem(last=False)
        return respond({"id": key, **snapshot(run)})
    if method == "POST" and path.startswith("/api/runs/"):
        key = path[len("/api/runs/"):]
        run = RUNS.get(key)
        if run is None:
            return respond({"error": "This run expired. Apply settings to start it again."}, "404 Not Found")
        generation = read_settings(environ).get("generation")
        if type(generation) is not int or generation < 0:
            raise ValueError("Invalid generation number.")
        if generation not in (run.number, run.number - 1):
            return respond({"error": "This run is out of sync. Apply settings to restart it."}, "409 Conflict")
        RUNS.move_to_end(key)
        if generation == run.number:
            run.step()
        return respond(snapshot(run))
    return respond({"error": "Page not found."}, "404 Not Found")


def respond(data, status="200 OK"):
    return status, "application/json", json.dumps(data).encode()


def application(environ, start_response):
    try:
        status, content_type, body = route(environ)
    except (ValueError, TypeError, OverflowError) as error:
        status, content_type, body = respond({"error": str(error)}, "400 Bad Request")
    start_response(status, [
        ("Content-Type", content_type), ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
    ])
    return [body]
