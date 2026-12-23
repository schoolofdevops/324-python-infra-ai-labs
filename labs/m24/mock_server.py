"""Five simulated hosts for the m24 lab, all on 127.0.0.1.

8724 gpu-host-01  healthy, answers after about a second
8725 app-node-01  503 on the first request of a correlation ID, then healthy
8726 gpu-host-02  too slow: answers after 3 seconds
8727 app-node-02  always 401
8728 gpu-host-03  200, but the body is not JSON

Any port also answers /_stats (calls per host, most hosts probed at once)
and /_reset (zero the counters).
"""
import json
import select
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LATENCY_S = 1.0
SLOW_S = 3.0
HOSTS = {
    8724: "gpu-host-01",
    8725: "app-node-01",
    8726: "gpu-host-02",
    8727: "app-node-02",
    8728: "gpu-host-03",
}

LOCK = threading.Lock()
CALLS = {port: 0 for port in HOSTS}
SEEN = set()          # (port, correlation_id) pairs that already got a 503
ACTIVE = {}           # correlation_id -> requests in flight
PEAK = 0              # most distinct correlation IDs in flight at once


def reset():
    global PEAK
    with LOCK:
        for port in CALLS:
            CALLS[port] = 0
        SEEN.clear()
        PEAK = 0


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, code, body, ctype="application/json"):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def wait(self, seconds):
        """Sleep, but stop early when the client has hung up. False means it left."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            ready, _, _ = select.select([self.connection], [], [], 0.05)
            if ready:
                try:
                    if self.connection.recv(1, socket.MSG_PEEK) == b"":
                        return False
                except OSError:
                    return False
        return True

    def do_GET(self):
        global PEAK
        port = self.server.server_address[1]
        name = HOSTS[port]
        if self.path == "/_reset":
            reset()
            return self.reply(200, json.dumps({"reset": True}))
        if self.path == "/_stats":
            with LOCK:
                stats = {"calls": {HOSTS[p]: CALLS[p] for p in HOSTS}, "peak_parallel_probes": PEAK}
            return self.reply(200, json.dumps(stats) + "\n")

        cid = self.headers.get("X-Correlation-ID") or f"anon-{time.monotonic_ns()}"
        with LOCK:
            CALLS[port] += 1
            ACTIVE[cid] = ACTIVE.get(cid, 0) + 1
            PEAK = max(PEAK, len(ACTIVE))
            first_time = (port, cid) not in SEEN
            if port == 8725:
                SEEN.add((port, cid))
        try:
            if not self.wait(SLOW_S if port == 8726 else LATENCY_S):
                return
            if port == 8725 and first_time:
                return self.reply(503, json.dumps({"error": "busy, try again"}))
            if port == 8727:
                return self.reply(401, json.dumps({"error": "unauthorized"}))
            if port == 8728:
                return self.reply(200, "<html>maintenance page</html>", "text/html")
            return self.reply(200, json.dumps({"host": name, "status": "healthy"}))
        finally:
            with LOCK:
                ACTIVE[cid] -= 1
                if ACTIVE[cid] == 0:
                    del ACTIVE[cid]


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # clients that give up early cause broken pipes; ignore them


def main():
    servers = []
    try:
        for port in HOSTS:
            servers.append(QuietServer(("127.0.0.1", port), Handler))
    except OSError as exc:
        print(f"Cannot listen on ports 8724-8728: {exc}", file=sys.stderr)
        return 1
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    print("Mock hosts ready on 127.0.0.1:8724-8728", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
