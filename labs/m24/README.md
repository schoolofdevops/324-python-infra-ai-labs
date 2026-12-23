# Lab m24: structured logging, retries and concurrency

You build `prober.py` step by step on the lab page. It probes five simulated
hosts on `127.0.0.1` ports 8724 to 8728, which `mock_server.py` serves.

- `mock_server.py`: the five simulated hosts (healthy, transient 503, slow, 401, invalid JSON).
- `requirements.txt`: the one dependency (`httpx`).
- `solution/`: finished copies of `prober.py` and `async_prober.py` to compare against.

Start with the lab page, `Lab: Structured Logging, Retries and Concurrency`.
