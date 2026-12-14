"""Book code 17.5: bucket + Docker Lambda, bucket name passed as an env var (no hard-coded name)."""
import aws_cdk as cdk
from aws_cdk import aws_lambda as _lambda
from aws_cdk import aws_s3 as s3
from constructs import Construct


class ColocatedStack(cdk.Stack):
    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        bucket = s3.Bucket(
            scope=self, id="MyBucket",
            removal_policy=cdk.RemovalPolicy.DESTROY,  # book: demo only
            auto_delete_objects=True,
        )

        function = _lambda.DockerImageFunction(
            scope=self, id="MyFunction",
            code=_lambda.DockerImageCode.from_image_asset(directory="app"),
            environment={"BUCKET_NAME": bucket.bucket_name},
        )

        bucket.grant_write(function)
