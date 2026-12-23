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


def main():
    client = make_client()
    objects = list_objects(client)
    print(f"bucket  : {BUCKET}")
    print(f"objects : {len(objects)}")
    print(f"bytes   : {sum(obj['Size'] for obj in objects)}")


if __name__ == "__main__":
    main()
