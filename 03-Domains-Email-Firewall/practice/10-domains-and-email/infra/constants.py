"""Placeholder values. The domain is the reserved example.com; replace with your own domain."""

from enum import StrEnum

REGION = "us-east-1"

# Placeholder account IDs (not real accounts)
ACCOUNT_IDS = {
    "sandbox": "444444444444",
    "staging": "222222222222",
    "production": "333333333333",
}

# Placeholder VPC ID. The book looks this up from SSM; here it is a fixed value (see README)
PLATFORM_VPC_ID = "vpc-0123456789abcdef0"
PLATFORM_AZS = ["us-east-1a", "us-east-1b"]


class DomainName(StrEnum):
    EXAMPLE = "example.com"
