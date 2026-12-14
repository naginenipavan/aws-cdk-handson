import aws_cdk as cdk
import pytest

from aws_cdk.assertions import Match, Template

from org_s3 import OrgBucket

LOOKUP_KEY = (
    "ssm:account=111111111111:parameterName=/org-platform/access-logs/bucket/arn:region=us-east-1"
)


def make_template(**bucket_kwargs) -> Template:
    # The access-logs ARN comes from context, so no AWS call is needed
    app = cdk.App(context={LOOKUP_KEY: "arn:aws:s3:::org-access-logs-example"})
    stack = cdk.Stack(
        app,
        "TestStack",
        env=cdk.Environment(account="111111111111", region="us-east-1"),
    )
    OrgBucket(scope=stack, id="MyBucket", **bucket_kwargs)
    return Template.from_stack(stack)


def test_defaults_are_enforced():
    template = make_template()

    template.has_resource_properties(
        "AWS::S3::Bucket",
        {
            "BucketEncryption": {
                "ServerSideEncryptionConfiguration": [
                    {"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
                ]
            },
            "PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "BlockPublicPolicy": True,
                "IgnorePublicAcls": True,
                "RestrictPublicBuckets": True,
            },
            "VersioningConfiguration": {"Status": "Enabled"},
            "OwnershipControls": {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]},
            "LoggingConfiguration": {"LogFilePrefix": "S3Logs/"},
        },
    )


def test_default_lifecycle_rules_are_added():
    template = make_template()

    template.has_resource_properties(
        "AWS::S3::Bucket",
        {
            "LifecycleConfiguration": {
                "Rules": Match.array_with(
                    [
                        Match.object_like(
                            {"AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}}
                        )
                    ]
                )
            }
        },
    )


def test_lifecycle_rules_can_be_turned_off():
    template = make_template(use_default_lifecycle_rules=False)

    bucket = next(iter(template.find_resources("AWS::S3::Bucket").values()))
    assert "LifecycleConfiguration" not in bucket["Properties"]


def test_one_bucket_is_created():
    template = make_template()
    template.resource_count_is("AWS::S3::Bucket", 1)
