from constructs import Construct
from aws_cdk import Aws, Duration
from aws_cdk import aws_iam as iam
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_ssm as ssm

# Regional ELB service account for us-east-1 (public AWS value, region-specific)
ELB_ACCOUNT_US_EAST_1 = "127311923021"


class B2AccessLogs(Construct):
    """Create resources for storing access logs"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        bucket = s3.Bucket(
            scope=self,
            id="Bucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_PREFERRED,
            access_control=s3.BucketAccessControl.LOG_DELIVERY_WRITE,
            encryption=s3.BucketEncryption.S3_MANAGED,
            versioned=False,
        )

        bucket.add_lifecycle_rule(
            transitions=[
                s3.Transition(
                    storage_class=s3.StorageClass.INFREQUENT_ACCESS,
                    transition_after=Duration.days(60),
                )
            ],
        )

        # Allow S3 server access logging to write to the bucket
        bucket.add_to_resource_policy(
            permission=iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["s3:PutObject"],
                resources=[bucket.arn_for_objects("*")],
                principals=[iam.ServicePrincipal(service="logging.s3.amazonaws.com")],
                conditions={"StringEquals": {"aws:SourceAccount": [Aws.ACCOUNT_ID]}},
            )
        )

        # Allow the ELB service account to write access logs
        bucket.add_to_resource_policy(
            permission=iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["s3:PutObject"],
                resources=[bucket.arn_for_objects("*")],
                principals=[iam.AccountPrincipal(account_id=ELB_ACCOUNT_US_EAST_1)],
            )
        )

        ssm.StringParameter(
            scope=self,
            id="BucketArn",
            string_value=bucket.bucket_arn,
            description="Access Logs bucket ARN",
            parameter_name="/platform/access-logs/bucket/arn",
        )

        ssm.StringParameter(
            scope=self,
            id="BucketName",
            string_value=bucket.bucket_name,
            description="Access Logs bucket name",
            parameter_name="/platform/access-logs/bucket/name",
        )
