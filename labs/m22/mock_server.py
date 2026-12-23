"""Local mock of an OpenAI-compatible chat completions endpoint.

Listens on 127.0.0.1:8722 only. No model, no GPU, no API key.
Paths:
  /v1/chat/completions  valid answer with usage
  /v1/broken-200        HTTP 200 whose body has no choices
  /v1/no-usage          valid answer, usage field missing
  /v1/empty-content     HTTP 200, choices present, completion text empty
  /v1/unavailable       HTTP 503
  /v1/slow              valid answer after 3.5 seconds
  GET /health           readiness probe
The server never prints request bodies.
"""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", 8722

USAGE = {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}


def answer(content="ok", usage=USAGE):
    body = {
        "id": "chatcmpl-lab-001",
        "object": "chat.completion",
        "model": "lab-model",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
    }
    if usage is not None:
        body["usage"] = usage
    return body


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": {"message": "not found"}})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)  # read and discard; the body is never logged
        if self.path == "/v1/chat/completions":
            self._send(200, answer())
        elif self.path == "/v1/broken-200":
            self._send(200, {"error": {"message": "model is loading", "type": "unavailable"}})
        elif self.path == "/v1/no-usage":
            self._send(200, answer(usage=None))
        elif self.path == "/v1/empty-content":
            self._send(200, answer(content=""))
        elif self.path == "/v1/unavailable":
            self._send(503, {"error": {"message": "overloaded"}})
        elif self.path == "/v1/slow":
            time.sleep(3.5)
            self._send(200, answer())
        else:
            self._send(404, {"error": {"message": "not found"}})

    def log_message(self, format, *args):
        pass  # keep request lines and bodies out of the terminal


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"mock inference server on http://{HOST}:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
