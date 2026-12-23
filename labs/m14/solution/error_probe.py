from botocore.exceptions import ClientError

from cloud_inventory import BUCKET, make_client

client = make_client()
try:
    client.get_object_tagging(Bucket=BUCKET, Key="eval/does-not-exist.bin")
except ClientError as err:
    print("code    :", err.response["Error"]["Code"])
    print("status  :", err.response["ResponseMetadata"]["HTTPStatusCode"])
    print("message :", err.response["Error"]["Message"])
