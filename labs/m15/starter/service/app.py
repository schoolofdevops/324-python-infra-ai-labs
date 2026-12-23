"""A tiny web service with a health endpoint."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("APP_VERSION", "unset")
START_DELAY = float(os.environ.get("START_DELAY", "0"))
STARTED = time.monotonic()
GREETING = "hello from the opsgate image lab"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/healthz":
            if time.monotonic() - STARTED < START_DELAY:
                self._send(503, {"status": "starting", "version": VERSION})
            else:
                self._send(200, {"status": "ok", "version": VERSION})
        elif self.path == "/":
            self._send(200, {"message": GREETING, "version": VERSION})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    print(f"web {VERSION}: listening on 0.0.0.0:8000, ready after {START_DELAY:g}s", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
