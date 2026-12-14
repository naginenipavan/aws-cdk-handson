from constructs import Construct
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_iam as iam

from infra.constructs.b1.aurora_db import B1AuroraDB
from infra.constructs.b1.docker_lambda import B1DockerLambdaFunction


class B2EmailService(Construct):
    """Email service: event-triggered Lambda that sends mail with SES and records mailings"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.IVpc,
        event_bus: events.IEventBus,
        aurora_db: B1AuroraDB,
        cors_origins: list[str],
    ) -> None:
        super().__init__(scope, id)

        self.security_group = ec2.SecurityGroup(scope=self, id="SecurityGroup", vpc=vpc,
                                                description="Security group for the email service")

        events_lambda = B1DockerLambdaFunction(
            scope=self, id="EventsLambda",
            timeout_seconds=90, memory_size=256,
            directory="functions/email_service", dockerfile="Dockerfile.lambda",
            cmd=["code.event_handler.handler"],
            vpc=vpc, security_group=self.security_group,
            dead_letter_queue_enabled=True,
            environment_vars={
                "EVENT_BUS_NAME": event_bus.event_bus_name,
                "DB_SECRET_NAME": aurora_db.cluster.secret.secret_name,
                "CORS_ORIGINS": ",".join(cors_origins),
            },
        )

        aurora_db.security_group.add_ingress_rule(peer=self.security_group, connection=ec2.Port.tcp(5432))
        aurora_db.cluster.secret.grant_read(events_lambda.function)
        event_bus.grant_put_events_to(events_lambda.function)

        events_lambda.function.role.add_to_principal_policy(iam.PolicyStatement(
            actions=["ses:SendEmail", "ses:SendRawEmail"],
            resources=["*"],  # book: restrict to the verified identity in real life
        ))

        # Trigger the Lambda for the two events the download service publishes
        events.Rule(
            scope=self, id="TriggerRule",
            event_bus=event_bus,
            event_pattern=events.EventPattern(
                source=events.Match.exact_string("downloadService"),
                detail_type=events.Match.any_of("book.requested", "book.downloaded"),
            ),
            targets=[targets.LambdaFunction(events_lambda.function)],
        )
