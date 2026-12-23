"""Compute time-to-first-chunk from a captured server-sent events stream."""
import json
import re
import sys


def parse(path):
    offset = None
    first_chunk = None
    first_content = None
    chunks = 0
    skipped = 0
    chars = 0
    done = False
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            line = raw.strip()
            marker = re.match(r"# t=([0-9.]+)", line)
            if marker:
                offset = float(marker.group(1))
                continue
            if not line.startswith("data:"):
                continue
            body = line[len("data:"):].strip()
            if body == "[DONE]":
                done = True
                break
            try:
                delta = json.loads(body)["choices"][0]["delta"]
            except (ValueError, KeyError, IndexError, TypeError):
                skipped += 1
                continue
            chunks += 1
            if first_chunk is None:
                first_chunk = offset
            content = delta.get("content") or ""
            if content:
                chars += len(content)
                if first_content is None:
                    first_content = offset
    return {
        "chunks": chunks,
        "skipped": skipped,
        "first_chunk": first_chunk,
        "first_content": first_content,
        "completion_chars": chars,
        "complete": done,
    }


def main(argv):
    if len(argv) != 2:
        print("usage: parse_sse.py <capture file>", file=sys.stderr)
        return 2
    try:
        result = parse(argv[1])
    except OSError as exc:
        print(f"cannot read capture: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(
        f"chunks={result['chunks']} skipped={result['skipped']} "
        f"first_chunk={result['first_chunk']}s first_content={result['first_content']}s "
        f"completion_chars={result['completion_chars']} complete={result['complete']}"
    )
    return 0 if result["complete"] and result["skipped"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
