"""Inventory the objects of one bucket on a local mock cloud endpoint."""
import os
import sys
from urllib.parse import urlparse

import boto3
from botocore.config import Config

# Flag > environment variable > default (the contract's precedence). Only 127.0.0.1 is allowed.
ENDPOINT = os.environ.get("CLOUD_ENDPOINT", "http://127.0.0.1:5714")
REGION = "us-east-1"
BUCKET = "cloudpulse-scratch"
PAGE_SIZE = 10


def make_client():
    """Build an S3 client that talks to the local mock and nothing else."""
    if urlparse(ENDPOINT).hostname != "127.0.0.1":
        print(f"error: refusing endpoint {ENDPOINT}: this lab talks to 127.0.0.1 only", file=sys.stderr)
        raise SystemExit(2)
    return boto3.client(
        "s3",
        region_name=REGION,
        endpoint_url=ENDPOINT,
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        config=Config(
            connect_timeout=2,
            read_timeout=5,
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def list_objects(client):
    """Return every object in the bucket, page by page."""
    paginator = client.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=BUCKET, PaginationConfig={"PageSize": PAGE_SIZE})
    objects = []
    for page in pages:
        objects.extend(page.get("Contents", []))
    return objects


def main():
    client = make_client()
    objects = list_objects(client)
    print(f"bucket  : {BUCKET}")
    print(f"objects : {len(objects)}")
    print(f"bytes   : {sum(obj['Size'] for obj in objects)}")


if __name__ == "__main__":
    main()
