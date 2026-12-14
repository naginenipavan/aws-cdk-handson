import aws_cdk as cdk
from aws_cdk.assertions import Template

from src.stack import BucketStack


def template() -> Template:
    app = cdk.App()
    return Template.from_stack(BucketStack(app, "CiCd-test"))


def test_one_bucket_is_created():
    template().resource_count_is("AWS::S3::Bucket", 1)


def test_bucket_is_private_and_encrypted():
    template().has_resource_properties(
        "AWS::S3::Bucket",
        {
            "PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "BlockPublicPolicy": True,
                "IgnorePublicAcls": True,
                "RestrictPublicBuckets": True,
            },
            "BucketEncryption": {
                "ServerSideEncryptionConfiguration": [
                    {"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}
                ]
            },
            "VersioningConfiguration": {"Status": "Enabled"},
        },
    )
