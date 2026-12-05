"""Local web dashboard using only the Python standard library."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .experiment import build_problem, compare

PAGE = Path(__file__).resolve().parent.parent / "web" / "index.html"


def simulate(query):
    """Validate query parameters, run the comparison, return JSON-ready data."""

    def number(name, default, low, high, kind=int):
        value = kind(query.get(name, [default])[0])
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")
        return value

    seed = number("seed", 1, 0, 1_000_000)
    problem = build_problem(
        vehicles=number("vehicles", 3500, 500, 7000),
        compliance=number("compliance", 1.0, 0.0, 1.0, float),
        seed=seed,
        closure=number("closure", 0, 0, 1) == 1,
    )
    results = compare(problem, seed=seed)
    for result in results.values():
        del result["assignment"]
    network = problem.network
    return {
        "nodes": network.nodes,
        "roads": [
            {"start": r.start, "end": r.end, "kind": r.kind, "capacity": r.capacity}
            for r in network.roads
        ],
        "results": results,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.reply(200, "text/html; charset=utf-8", PAGE.read_bytes())
        elif url.path == "/api/simulate":
            try:
                body, status = simulate(parse_qs(url.query)), 200
            except ValueError as error:
                body, status = {"error": str(error)}, 400
            self.reply(status, "application/json", json.dumps(body).encode())
        else:
            self.reply(404, "text/plain", b"Not found")

    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(port=8000):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Dashboard running at http://127.0.0.1:{port}  (press Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
