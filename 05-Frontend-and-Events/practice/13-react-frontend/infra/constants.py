"""Placeholder values. Replace with your own IDs and domain before a real deploy."""

REGION = "us-east-1"
PRODUCTION_ACCOUNT = "333333333333"
SANDBOX_ACCOUNT = "444444444444"
DOMAIN = "example.com"

# Values the book reads from SSM (see README). Here they are fixed placeholders.
HOSTED_ZONE_ID = "Z0000000000EXAMPLE"
CERTIFICATE_ARN = f"arn:aws:acm:{REGION}:{PRODUCTION_ACCOUNT}:certificate/00000000-0000-0000-0000-000000000000"
ACCESS_LOGS_BUCKET_ARN = f"arn:aws:s3:::example-access-logs-{PRODUCTION_ACCOUNT}"
WAF_WEB_ACL_ARN = (
    f"arn:aws:wafv2:{REGION}:{PRODUCTION_ACCOUNT}:global/webacl/cloudfront/00000000-0000-0000-0000-000000000000"
)
