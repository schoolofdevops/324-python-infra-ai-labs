"""opsgate smoke: probe an OpenAI-compatible endpoint."""
import argparse
import hashlib
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel, Field, ValidationError

BASE_URL = "http://127.0.0.1:8722"
ENDPOINTS = [
    "/v1/chat/completions",
    "/v1/broken-200",
    "/v1/no-usage",
    "/v1/empty-content",
    "/v1/slow",
]
TIMEOUT_SECONDS = 2.0
MAX_ATTEMPTS = 3
RETRY_STATUS = {502, 503, 504}
RATE_CARD = Path(__file__).with_name("rate_card.yaml")

log = logging.getLogger("smoke")


class Message(BaseModel):
    content: str = Field(min_length=1)


class Choice(BaseModel):
    message: Message


class Usage(BaseModel):
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)


class ChatResponse(BaseModel):
    choices: list[Choice] = Field(min_length=1)
    usage: Usage | None = None


def load_rate_card(path=RATE_CARD):
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def estimate_cost(usage, card):
    if usage is None:
        return None
    rates = card["per_1k_tokens"]
    cost = (
        usage.prompt_tokens / 1000 * rates["prompt"]
        + usage.completion_tokens / 1000 * rates["completion"]
    )
    return round(cost, 6)


def fetch(url, prompt, timeout, attempts):
    """POST with a bounded retry. Retry only timeouts and 502/503/504."""
    payload = {
        "model": "lab-model",
        "messages": [{"role": "user", "content": prompt}],
    }
    limit = min(attempts, MAX_ATTEMPTS)
    for attempt in range(1, limit + 1):
        try:
            response = httpx.post(url, json=payload, timeout=httpx.Timeout(timeout))
        except httpx.TimeoutException:
            response = None
        except httpx.TransportError as exc:
            return None, f"transport error: {type(exc).__name__}", attempt
        else:
            if response.status_code not in RETRY_STATUS:
                return response, "", attempt
        if attempt < limit:
            time.sleep(0.2 * 2 ** (attempt - 1))
    reason = f"timeout after {timeout}s" if response is None else ""
    return response, reason, limit


def probe(path, card, prompt, timeout, attempts):
    digest = hashlib.sha256(prompt.encode()).hexdigest()[:8]
    log.info("probe %s prompt_chars=%d prompt_sha256=%s", path, len(prompt), digest)
    started = time.monotonic()
    response, reason, used = fetch(BASE_URL + path, prompt, timeout, attempts)
    finding = {
        "resource": path,
        "status": "UNKNOWN",
        "reason": reason,
        "source": BASE_URL + path,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "http_status": None,
        "latency_ms": round((time.monotonic() - started) * 1000),
        "attempts": used,
        "cost_usd": None,
    }
    if response is None:
        return finding
    finding["http_status"] = response.status_code
    if response.status_code != 200:
        finding.update(status="CRITICAL", reason=f"HTTP {response.status_code}")
        return finding
    try:
        parsed = ChatResponse.model_validate(response.json())
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        finding.update(status="CRITICAL", reason=f"invalid body: {where}: {first['msg']}")
        return finding
    except ValueError:
        finding.update(status="CRITICAL", reason="body is not valid JSON")
        return finding
    log.info("answer %s completion_chars=%d", path, len(parsed.choices[0].message.content))
    finding["cost_usd"] = estimate_cost(parsed.usage, card)
    if parsed.usage is None:
        finding.update(status="WARN", reason="usage missing, cost unknown")
    else:
        finding.update(status="OK", reason="valid response")
    return finding


def show(finding):
    print(
        f"{finding['status']:<9}{finding['resource']:<22}"
        f"http={finding['http_status']} latency_ms={finding['latency_ms']} "
        f"cost_usd={finding['cost_usd']} attempts={finding['attempts']} "
        f"{finding['reason']}"
    )


def exit_code(findings):
    statuses = {finding["status"] for finding in findings}
    if "UNKNOWN" in statuses:
        return 2
    if statuses - {"OK"}:
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Smoke test an inference endpoint")
    parser.add_argument("--prompt", default="Reply with the word ok.")
    parser.add_argument("--timeout", type=float, default=TIMEOUT_SECONDS)
    parser.add_argument("--attempts", type=int, default=1)
    parser.add_argument("--only", help="probe one path instead of all of them")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)
    if args.attempts < 1:
        parser.error("--attempts must be at least 1")
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    try:
        card = load_rate_card()
    except (OSError, yaml.YAMLError) as exc:
        print(f"cannot read rate card: {type(exc).__name__}", file=sys.stderr)
        return 2
    paths = [args.only] if args.only else ENDPOINTS
    findings = [probe(p, card, args.prompt, args.timeout, args.attempts) for p in paths]
    if args.format == "json":
        print(json.dumps(findings, indent=2, sort_keys=True))
    else:
        for finding in findings:
            show(finding)
    return exit_code(findings)


if __name__ == "__main__":
    sys.exit(main())
