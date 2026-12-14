import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from constructs import Construct


class BucketStack(cdk.Stack):
    """The only resource in this chapter's pipeline demo: one private, encrypted bucket"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        s3.Bucket(
            scope=self,
            id="Bucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            versioned=True,
        )
