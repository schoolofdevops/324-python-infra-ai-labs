#!/usr/bin/env python3
"""A tiny CI API for the lab. It answers like the GitHub check-runs endpoint:

    GET /repos/<owner>/<repo>/commits/<sha>/check-runs?per_page=N&page=N

It listens on 127.0.0.1 only and accepts only the synthetic lab token.
Check results come from work/ci-fixture.json, written by make_sample_repo.sh.
Stop it with Ctrl+C.
"""
import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

HOST = "127.0.0.1"
PORT = 8718
LAB_TOKEN = "lab-not-a-real-token"
REPO_PATH = "/repos/cloudpulse/sample-service/commits/"
DEFAULT_FIXTURE = Path(__file__).resolve().parent / "work" / "ci-fixture.json"


class Handler(BaseHTTPRequestHandler):
    server_version = "mock-ci/1.0"
    fixture = {}
    rate_limited_once = False  # the first request for page 2 or later gets a 429

    def log_request(self, code="-", size="-"):
        print(f"{self.command} {self.path} -> {code}", file=sys.stderr, flush=True)

    def log_message(self, format, *args):  # silence the default access log
        pass

    def reply(self, code, body, headers=None):
        payload = json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.headers.get("Authorization") != f"Bearer {LAB_TOKEN}":
            return self.reply(401, {"message": "Bad credentials"})

        parts = urlsplit(self.path)
        if not (parts.path.startswith(REPO_PATH) and parts.path.endswith("/check-runs")):
            return self.reply(404, {"message": "Not Found"})
        sha = parts.path[len(REPO_PATH):-len("/check-runs")]
        runs = self.fixture.get(sha)
        if runs is None:
            return self.reply(422, {"message": f"No commit found for SHA: {sha}"})

        query = parse_qs(parts.query)
        try:
            per_page = min(int(query.get("per_page", ["30"])[0]), 100)
            page = max(int(query.get("page", ["1"])[0]), 1)
        except ValueError:
            return self.reply(422, {"message": "per_page and page must be integers"})

        if page >= 2 and not Handler.rate_limited_once:
            Handler.rate_limited_once = True
            return self.reply(
                429,
                {"message": "You have exceeded a secondary rate limit."},
                {"Retry-After": "1"},
            )

        start = (page - 1) * per_page
        items = [
            {"id": 1000 + index, "name": run["name"], "head_sha": run["head_sha"],
             "status": run["status"], "conclusion": run["conclusion"]}
            for index, run in enumerate(runs[start:start + per_page], start=start)
        ]
        base = f"http://{HOST}:{self.server.server_port}{parts.path}?per_page={per_page}"
        last_page = max(1, -(-len(runs) // per_page))
        links = []
        if page < last_page:
            links.append(f'<{base}&page={page + 1}>; rel="next"')
            links.append(f'<{base}&page={last_page}>; rel="last"')
        headers = {"Link": ", ".join(links)} if links else {}
        self.reply(200, {"total_count": len(runs), "check_runs": items}, headers)


def main():
    parser = argparse.ArgumentParser(description="Mock CI API for the release lab")
    parser.add_argument("--fixture", default=str(DEFAULT_FIXTURE))
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    try:
        Handler.fixture = json.loads(Path(args.fixture).read_text())
    except (OSError, ValueError) as exc:
        print(f"cannot read fixture {args.fixture}: {exc}", file=sys.stderr)
        return 2
    server = ThreadingHTTPServer((HOST, args.port), Handler)
    print(f"mock CI API listening on http://{HOST}:{args.port} (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
