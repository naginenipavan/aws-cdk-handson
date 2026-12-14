"""Book code 17.9: share the bucket ARN through an SSM parameter (soft dependency)."""
import aws_cdk as cdk
from aws_cdk import aws_iam as iam
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_ssm as ssm
from constructs import Construct


class ProducerStack(cdk.Stack):
    """Define the bucket and publish its ARN"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        self.bucket = s3.Bucket(scope=self, id="MyBucket")
        ssm.StringParameter(
            scope=self, id="MyBucketArnParameter",
            string_value=self.bucket.bucket_arn,
            parameter_name="/my-app/my-bucket/arn",
        )


class ConsumerStack(cdk.Stack):
    """Read the ARN from SSM and grant read access"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)
        bucket_arn = ssm.StringParameter.value_for_string_parameter(
            scope=self, parameter_name="/my-app/my-bucket/arn",
        )
        bucket = s3.Bucket.from_bucket_arn(scope=self, id="MyBucket", bucket_arn=bucket_arn)
        self.user = iam.User(scope=self, id="MyUser")
        bucket.grant_read(self.user)
