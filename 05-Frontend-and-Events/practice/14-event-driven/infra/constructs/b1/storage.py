from constructs import Construct
from aws_cdk import Duration
from aws_cdk import aws_s3 as s3


class B1Storage(Construct):
    """Store events in S3 and send S3 object-created events to the default Event Bus"""

    def __init__(self, scope: Construct, id: str, access_logs_bucket: s3.IBucket) -> None:
        super().__init__(scope, id)

        self.bucket = s3.Bucket(
            scope=self,
            id="Bucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            server_access_logs_bucket=access_logs_bucket,
            server_access_logs_prefix="S3Logs/",
            event_bridge_enabled=True,  # sends events to the default Event Bus
        )

        self.bucket.add_lifecycle_rule(
            transitions=[
                s3.Transition(
                    storage_class=s3.StorageClass.INTELLIGENT_TIERING,
                    transition_after=Duration.days(60),
                )
            ],
        )
