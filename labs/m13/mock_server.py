"""Local mock inventory API for the HTTP clients lab. Listens on 127.0.0.1 only."""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOST, PORT = "127.0.0.1", 8713
TOKEN = "lab-not-a-real-token"  # synthetic, never a real credential
BASE = f"http://{HOST}:{PORT}"

# Cursor pagination: each page names the cursor of the next one.
HOST_PAGES = {
    "": ([{"hostname": "gpu-host-01", "rack": "R01"}, {"hostname": "gpu-host-02", "rack": "R01"}], "c2"),
    "c2": ([{"hostname": "app-node-01", "rack": "R02"}, {"hostname": "app-node-02", "rack": "R02"}], "c3"),
    "c3": ([{"hostname": "gpu-host-03", "rack": "R01"}], None),
}

# Link-header pagination: the page number is in the URL, the next page is in a header.
BUILD_PAGES = {
    1: [{"build": 101, "result": "passed"}, {"build": 102, "result": "passed"}],
    2: [{"build": 103, "result": "failed"}, {"build": 104, "result": "passed"}],
    3: [{"build": 105, "result": "passed"}],
}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload, headers=None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        return self.headers.get("Authorization") == f"Bearer {TOKEN}"

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)

        if url.path == "/unauth":
            return self.send_json(401, {"error": "unauthorized"})

        if url.path == "/slow":
            time.sleep(3)
            return self.send_json(200, {"status": "late"})

        if url.path == "/bad-json":
            body = b'{"hosts": [{"hostname": "gpu-host-01"'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if url.path.startswith("/api/") and not self.authorized():
            return self.send_json(401, {"error": "unauthorized"})

        if url.path == "/api/hosts":
            cursor = query.get("cursor", [""])[0]
            if cursor not in HOST_PAGES:
                return self.send_json(404, {"error": "unknown cursor"})
            hosts, next_cursor = HOST_PAGES[cursor]
            return self.send_json(200, {"hosts": hosts, "next_cursor": next_cursor})

        if url.path == "/api/builds":
            page = int(query.get("page", ["1"])[0])
            if page not in BUILD_PAGES:
                return self.send_json(404, {"error": "unknown page"})
            headers = {}
            if page + 1 in BUILD_PAGES:
                headers["Link"] = f'<{BASE}/api/builds?page={page + 1}>; rel="next"'
            return self.send_json(200, BUILD_PAGES[page], headers)

        if url.path == "/api/loop":
            # A broken server: every page says there is another page, forever.
            headers = {"Link": f'<{BASE}/api/loop>; rel="next"'}
            return self.send_json(200, [{"build": 0, "result": "passed"}], headers)

        return self.send_json(404, {"error": "not found"})

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Mock inventory API listening on {BASE}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
