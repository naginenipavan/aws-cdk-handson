from constructs import Construct
from aws_cdk import Duration
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_lambda as lambda_


class B1DockerLambdaFunction(Construct):
    """Container-image Lambda in the VPC, with a 4-minute warm-up ping (book: keeps cold starts away)"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        directory: str,
        dockerfile: str,
        cmd: list[str],
        vpc: ec2.IVpc,
        security_group: ec2.ISecurityGroup,
        environment_vars: dict[str, str],
        timeout_seconds: int = 30,
        memory_size: int = 256,
        dead_letter_queue_enabled: bool = False,
        warm_up: bool = True,
    ) -> None:
        super().__init__(scope, id)

        self.function = lambda_.DockerImageFunction(
            scope=self, id="Function",
            code=lambda_.DockerImageCode.from_image_asset(directory=directory, file=dockerfile, cmd=cmd),
            timeout=Duration.seconds(timeout_seconds),
            memory_size=memory_size,
            vpc=vpc,
            security_groups=[security_group],
            environment=environment_vars,
            dead_letter_queue_enabled=dead_letter_queue_enabled,
        )

        if warm_up:
            events.Rule(
                scope=self, id="WarmUpRule",
                schedule=events.Schedule.rate(Duration.minutes(4)),
                targets=[targets.LambdaFunction(self.function, event=events.RuleTargetInput.from_object({"warmup": True}))],
            )
