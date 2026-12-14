import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from constructs import Construct

from infra import constants as c
from infra.constructs.b1.eventbus import B1EventBus
from infra.constructs.b1.firehose import B1Firehose
from infra.constructs.b1.storage import B1Storage


class PubSubStack(cdk.Stack):
    """Event bus, event storage in S3, and Firehose between them"""

    def __init__(self, scope: Construct, id: str, *, buffer_interval_in_seconds: int = 60, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        access_logs = s3.Bucket.from_bucket_arn(scope=self, id="AccessLogsBucket", bucket_arn=c.ACCESS_LOGS_BUCKET_ARN)

        storage = B1Storage(scope=self, id="Storage", access_logs_bucket=access_logs)
        bus = B1EventBus(scope=self, id="EventBus")
        B1Firehose(
            scope=self,
            id="Firehose",
            bucket=storage.bucket,
            event_bus=bus.event_bus,
            buffer_interval_in_seconds=buffer_interval_in_seconds,
        )

        cdk.Tags.of(self).add(key="owner", value="Platform")
        cdk.Tags.of(self).add(key="repo", value="ch-pubsub")
