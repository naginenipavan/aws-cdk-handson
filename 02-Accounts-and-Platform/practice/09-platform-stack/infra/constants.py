"""Placeholder values. Replace with your own account IDs and org name before any real deploy."""

from enum import StrEnum


class AwsStage(StrEnum):
    SANDBOX = "sandbox"
    STAGING = "staging"
    PRODUCTION = "production"
    MANAGEMENT = "management"


# Placeholder account IDs (not real accounts)
ACCOUNT_IDS = {
    AwsStage.STAGING: "222222222222",
    AwsStage.PRODUCTION: "333333333333",
}

# Placeholder GitHub org/repo used in the OIDC trust policy
GITHUB_ORG = "your-org"

# Placeholder alarm e-mail addresses (use group aliases)
PLATFORM_ALARM_EMAIL = "aws+platform-alarms@example.com"
FRONTEND_ALARM_EMAIL = "aws+frontend-alarms@example.com"
