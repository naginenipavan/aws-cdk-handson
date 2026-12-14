"""Runtime code: never hard-codes the bucket name (book code 17.6)."""
import json
import os

import boto3

BUCKET_NAME = os.getenv("BUCKET_NAME", "bucket-name")
s3_client = boto3.client("s3")


def handler(event: dict, context: object) -> dict:
    """Write a small object to the bucket named in the environment."""
    s3_client.put_object(Bucket=BUCKET_NAME, Key="response.json", Body=json.dumps({"ok": True}).encode("utf-8"))
    return {"statusCode": 200}
