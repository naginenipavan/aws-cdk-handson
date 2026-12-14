"""Book 18.3.5: the alarm is part of the construct, so every function gets one."""
import aws_cdk as cdk
from aws_cdk import aws_cloudwatch as cw
from aws_cdk import aws_cloudwatch_actions as cw_actions
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_ssm as ssm
from constructs import Construct


class B1AlarmedFunction(Construct):
    def __init__(self, scope: Construct, id: str, *, alarm_topic_param: str,
                 memory_size: int = 256, timeout_seconds: int = 30) -> None:
        super().__init__(scope, id)
        self.function = lambda_.Function(
            scope=self, id="Function",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_inline("def lambda_handler(e, c):\n    return 'ok'"),
            memory_size=memory_size,
            timeout=cdk.Duration.seconds(timeout_seconds),
            log_group=logs.LogGroup(scope=self, id="LogGroup", retention=logs.RetentionDays.ONE_MONTH),
        )
        errors_alarm = cw.Alarm(
            scope=self, id="LambdaErrorsAlarm",
            alarm_description="Alarm if the Lambda function errors",
            metric=self.function.metric_errors(period=cdk.Duration.minutes(1)),
            threshold=0,
            evaluation_periods=1,
            comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
            actions_enabled=True,
        )
        topic = sns.Topic.from_topic_arn(
            scope=self, id="AlarmTopic",
            topic_arn=ssm.StringParameter.value_for_string_parameter(scope=self, parameter_name=alarm_topic_param),
        )
        errors_alarm.add_alarm_action(cw_actions.SnsAction(topic))


class B1ProblemFunction(Construct):
    """Book 18.3.6 'problem': configured from an environment variable."""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)
        import os
        self.function = lambda_.Function(
            scope=self, id="Function",
            runtime=lambda_.Runtime.PYTHON_3_11,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_inline("def lambda_handler(e, c):\n    return 'ok'"),
            memory_size=int(os.getenv("LAMBDA_MEMORY_SIZE")),
        )
