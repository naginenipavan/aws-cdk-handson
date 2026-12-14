import json

import aws_cdk as cdk
from aws_cdk.assertions import Template

from src.stack_aws_custom_resource import BatchStack
from src.stack_external_custom_resource import DatabricksStack


def test_batch_stack_has_two_aws_custom_resources():
    stack = BatchStack(cdk.App(), "BatchStack")
    template = Template.from_stack(stack)

    template.resource_count_is("Custom::AWS", 2)
    template.resource_count_is("AWS::Batch::ComputeEnvironment", 1)


def test_batch_stack_calls_the_expected_sdk_actions():
    stack = BatchStack(cdk.App(), "BatchStack")
    body = json.dumps(Template.from_stack(stack).to_json())

    assert "DescribeComputeEnvironmentsCommand" in body
    assert "UpdateClusterCommand" in body
    assert "containerInsights" in body


def test_databricks_stack_has_one_provider_and_one_storage_configuration():
    stack = DatabricksStack(cdk.App(), "DatabricksStack")
    template = Template.from_stack(stack)

    template.resource_count_is("AWS::CloudFormation::CustomResource", 1)
    template.resource_count_is("AWS::Lambda::Function", 2)  # our image Lambda + the provider framework Lambda
    template.has_resource_properties(
        "AWS::CloudFormation::CustomResource",
        {"DatabricksResource": "StorageConfiguration"},
    )
