"""Placeholder values. Replace with your own IDs before a real deploy. Nothing here is looked up at synth time."""

REGION = "us-east-1"
ACCOUNT = "333333333333"
STAGE = "sandbox"
DOMAIN = "example.com"
API_SUBDOMAIN = "api"
HOSTED_ZONE_ID = "Z0000000000EXAMPLE"
CERTIFICATE_ARN = f"arn:aws:acm:{REGION}:{ACCOUNT}:certificate/00000000-0000-0000-0000-000000000000"
KMS_KEY_ARN = f"arn:aws:kms:{REGION}:{ACCOUNT}:key/00000000-0000-0000-0000-000000000000"
EVENT_BUS_ARN = f"arn:aws:events:{REGION}:{ACCOUNT}:event-bus/example-pubsub"
EVENT_BUS_NAME = "example-pubsub"
VPN_CIDR_BLOCK = "192.168.0.0/18"  # the client CIDR from chapter 15
VPC_ID = "vpc-0123456789abcdef0"
AVAILABILITY_ZONES = [f"{REGION}a", f"{REGION}b"]
PRIVATE_SUBNET_IDS = ["subnet-0aaaaaaaaaaaaaaa1", "subnet-0aaaaaaaaaaaaaaa2"]
