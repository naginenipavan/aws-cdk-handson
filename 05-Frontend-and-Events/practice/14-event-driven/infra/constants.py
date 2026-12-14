"""Placeholder values for the practice. Replace with your own before a real deploy."""

REGION = "us-east-1"
SANDBOX_ACCOUNT = "444444444444"
# Book reads this from SSM (/platform/access-logs/bucket/arn). Placeholder here.
ACCESS_LOGS_BUCKET_ARN = f"arn:aws:s3:::example-access-logs-{SANDBOX_ACCOUNT}"
