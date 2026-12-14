import aws_cdk as cdk
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3
from constructs import Construct

from infra import constants as c
from infra.constructs.b1.alarmed_function import B1AlarmedFunction
from infra.constructs.b1.explicit_bucket import B1ExplicitBucket


class CodingStack(cdk.Stack):
    """One stack that shows each coding rule from chapter 18 that can be checked offline."""

    def __init__(self, scope: Construct, id: str, *, memory_size: int = 256, **kwargs) -> None:
        super().__init__(scope, id, termination_protection=True, **kwargs)

        # 18.2.3: tags cascade to every child construct
        cdk.Tags.of(self).add(key="owner", value="backend")
        cdk.Tags.of(self).add(key="cost-center", value="engineering")

        # 18.1.1 and 18.1.2: agnostic, hierarchical parameter name (no stage, no region)
        bucket = B1ExplicitBucket(scope=self, id="ExplicitBucket")
        self.parameter_name = "/s3/my-bucket/bucket-name"
        from aws_cdk import aws_ssm as ssm
        ssm.StringParameter(scope=self, id="BucketNameParameter",
                            parameter_name=self.parameter_name,
                            string_value=bucket.bucket.bucket_name)

        # 18.4.1: stateful resource, RETAIN, PascalCase id kept as the book names it
        self.stateful_bucket = s3.Bucket(scope=self, id="MyBucket",
                                         removal_policy=cdk.RemovalPolicy.RETAIN)

        # 18.2.1: no physical name; 18.2.2: PascalCase logical id
        vpc = ec2.Vpc.from_vpc_attributes(
            scope=self, id="Vpc", vpc_id=c.VPC_ID,
            availability_zones=[f"{c.REGION}a", f"{c.REGION}b"],
            private_subnet_ids=c.PRIVATE_SUBNET_IDS,
        )
        ec2.SecurityGroup(scope=self, id="SecurityGroup", vpc=vpc,
                          description="Changing the description will not cause a conflict")
        s3.Bucket(scope=self, id="this-bucket-has-an-awful-logical-id")

        # 18.3.5 alarm, 18.3.6 arguments
        B1AlarmedFunction(scope=self, id="AlarmedFunction",
                          alarm_topic_param=c.ALARM_TOPIC_ARN_PARAM, memory_size=memory_size)

        # 18.6.1: grants, not hand-written policies
        reader = iam.User(scope=self, id="Reader")
        bucket.bucket.grant_read(reader)
