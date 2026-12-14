import aws_cdk as cdk
from aws_cdk import aws_lambda as _lambda
from constructs import Construct

from infra.config import MicroserviceConfig


class ConfiguredStack(cdk.Stack):
    """One stack, configured by a dataclass instead of many keyword arguments"""

    def __init__(self, scope: Construct, id: str, *, config: MicroserviceConfig, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        _lambda.Function(
            scope=self, id="EmailLambda",
            runtime=_lambda.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=_lambda.Code.from_inline("def lambda_handler(e, c):\n    return 'ok'"),
            memory_size=config.lambda_memory,
            timeout=cdk.Duration.seconds(config.lambda_timeout_seconds),
            reserved_concurrent_executions=config.lambda_reserved_concurrent_executions,
            log_retention=config.lambda_log_retention,
        )
