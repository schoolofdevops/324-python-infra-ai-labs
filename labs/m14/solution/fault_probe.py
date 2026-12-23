import boto3
from botocore.config import Config
from botocore.exceptions import EndpointConnectionError, NoCredentialsError

config = Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 3, "mode": "standard"})

# 1. No credentials anywhere: the client is built, the first call fails before sending anything.
client = boto3.client("s3", region_name="us-east-1", endpoint_url="http://127.0.0.1:5714", config=config)
try:
    client.list_buckets()
except NoCredentialsError as err:
    print("NoCredentialsError  :", err)

# 2. Credentials present, nothing listening on the port.
client = boto3.client(
    "s3",
    region_name="us-east-1",
    endpoint_url="http://127.0.0.1:5999",
    aws_access_key_id="testing",
    aws_secret_access_key="testing",
    config=config,
)
try:
    client.list_buckets()
except EndpointConnectionError as err:
    print("EndpointConnectionError :", err)
