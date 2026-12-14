"""Book 18.3.4: every relevant property stated, even when it is the default."""
import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from constructs import Construct


class B1ExplicitBucket(Construct):
    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)
        self.bucket = s3.Bucket(
            scope=self,
            id="Bucket",
            access_control=s3.BucketAccessControl.PRIVATE,
            auto_delete_objects=False,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            event_bridge_enabled=False,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            removal_policy=cdk.RemovalPolicy.RETAIN,
            versioned=True,
        )
