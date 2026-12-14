"""Book code 17.7-17.8: passing a bucket object between stacks (creates a hard dependency)."""
import aws_cdk as cdk
from aws_cdk import aws_iam as iam
from aws_cdk import aws_s3 as s3
from constructs import Construct


class BadProducerStack(cdk.Stack):
    """Define the bucket"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        self.bucket = s3.Bucket(scope=self, id="MyBucket")


class BadConsumerStack(cdk.Stack):
    """Consume the bucket"""

    def __init__(self, scope: Construct, id: str, bucket: s3.Bucket, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        self.user = iam.User(scope=self, id="MyUser")
        bucket.grant_read(self.user)
