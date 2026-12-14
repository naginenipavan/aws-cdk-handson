import sys
from pathlib import Path

import aws_cdk as cdk
from aws_cdk.assertions import Template

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from stack import MyStack  # noqa: E402


def test_consumer_stack_gets_the_org_defaults():
    # Same value as cdk.context.json, passed in because tests do not read that file
    app = cdk.App(context={
        "ssm:account=111111111111:parameterName=/org-platform/access-logs/bucket/arn:region=us-east-1":
            "arn:aws:s3:::org-access-logs-example",
    })
    stack = MyStack(app, "Test", env=cdk.Environment(account="111111111111", region="us-east-1"))
    template = Template.from_stack(stack)

    template.resource_count_is("AWS::S3::Bucket", 1)
    template.has_resource_properties(
        "AWS::S3::Bucket",
        {"VersioningConfiguration": {"Status": "Enabled"}},
    )
