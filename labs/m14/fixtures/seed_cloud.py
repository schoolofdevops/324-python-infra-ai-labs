"""Seed the local mock cloud with 24 scratch objects. Safe to run again: it resets the bucket first."""
from urllib.parse import urlparse

import boto3
from botocore.config import Config

ENDPOINT = "http://127.0.0.1:5714"
REGION = "us-east-1"
BUCKET = "cloudpulse-scratch"
PREFIXES = ["eval", "export", "trace"]
KEEP_NUMBERS = {5, 10, 12, 20}


def main():
    if urlparse(ENDPOINT).hostname != "127.0.0.1":
        raise SystemExit("refusing to seed anything but 127.0.0.1")
    client = boto3.client(
        "s3",
        region_name=REGION,
        endpoint_url=ENDPOINT,
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        config=Config(connect_timeout=2, read_timeout=5),
    )
    client.create_bucket(Bucket=BUCKET)  # in us-east-1 this is accepted when the bucket already exists
    for obj in client.list_objects_v2(Bucket=BUCKET).get("Contents", []):
        client.delete_object(Bucket=BUCKET, Key=obj["Key"])
    counts = {"orphaned": 0, "active": 0, "keep": 0}
    for number in range(1, 25):
        state = "active" if number % 4 == 0 else "orphaned"
        tags = f"state={state}"
        if number in KEEP_NUMBERS:
            tags += "&keep=true"
            counts["keep"] += 1
        counts[state] += 1
        key = f"{PREFIXES[number % 3]}/obj-{number:03d}.bin"
        client.put_object(Bucket=BUCKET, Key=key, Body=b"x" * (1000 + number * 10), Tagging=tags)
    print(f"seeded bucket {BUCKET} at {ENDPOINT}")
    print(f"objects        : {sum(counts[s] for s in ('orphaned', 'active'))}")
    print(f"state=orphaned : {counts['orphaned']}")
    print(f"state=active   : {counts['active']}")
    print(f"keep=true      : {counts['keep']}")


if __name__ == "__main__":
    main()
