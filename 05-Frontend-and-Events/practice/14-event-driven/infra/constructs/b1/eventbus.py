from constructs import Construct
from aws_cdk import Aws, Duration
from aws_cdk import aws_events as events
from aws_cdk import aws_eventschemas as schemas
from aws_cdk import aws_ssm as ssm


class B1EventBus(Construct):
    """Custom Event Bus with a 90-day archive (replay) and schema discovery"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        self.event_bus = events.EventBus(scope=self, id="EventBus")

        self.event_bus.archive(
            id="Archive",
            description="PubSub Archive",
            event_pattern=events.EventPattern(account=[Aws.ACCOUNT_ID]),
            retention=Duration.days(90),
        )

        schemas.CfnDiscoverer(
            scope=self,
            id="EventSchemaDiscoverer",
            source_arn=self.event_bus.event_bus_arn,
            description="PubSub Event Schema Discoverer",
        )

        ssm.StringParameter(
            scope=self, id="EventBusArn",
            parameter_name="/pubsub/event-bus/arn",
            string_value=self.event_bus.event_bus_arn,
        )
        ssm.StringParameter(
            scope=self, id="EventBusName",
            parameter_name="/pubsub/event-bus/name",
            string_value=self.event_bus.event_bus_name,
        )
