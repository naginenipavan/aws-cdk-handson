"""Book code 17.12: configuration passed as arguments, or as a dataclass."""
from dataclasses import dataclass

from aws_cdk import aws_logs as logs


@dataclass
class MicroserviceConfig:
    lambda_memory: int = 256
    lambda_timeout_seconds: int = 30
    lambda_reserved_concurrent_executions: int = 2
    lambda_log_retention: logs.RetentionDays = logs.RetentionDays.THREE_MONTHS
