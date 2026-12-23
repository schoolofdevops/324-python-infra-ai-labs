import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from capcheck.capacity import evaluate_capacity
from capcheck.telemetry import fetch_reading


@pytest.fixture
def mock_server():
    reading = {"free_disk_gib": 42.5, "telemetry_age_seconds": 45}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps(reading).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield reading, f"http://127.0.0.1:{server.server_port}/host"
    server.shutdown()


def test_healthy_reading_over_http(mock_server):
    reading, url = mock_server
    assert evaluate_capacity(*fetch_reading(url)) == "OK"


def test_low_disk_reading_over_http(mock_server):
    reading, url = mock_server
    reading["free_disk_gib"] = 4.0
    assert evaluate_capacity(*fetch_reading(url)) == "CRITICAL"
