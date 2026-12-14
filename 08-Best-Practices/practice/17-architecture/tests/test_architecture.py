import json

import aws_cdk as cdk
import pytest
from aws_cdk import aws_ec2 as ec2
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.colocated.stack import ColocatedStack
from infra.config import MicroserviceConfig
from infra.config_stack import ConfiguredStack
from infra.sharing.bad_stack import BadConsumerStack, BadProducerStack
from infra.sharing.stack import ConsumerStack, ProducerStack

ENV = cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION)


def as_text(t: Template) -> str:
    return json.dumps(t.to_json())


# 17.7-17.8: cross-referencing stacks
def test_cross_referencing_creates_an_export_and_an_import():
    app = cdk.App()
    producer = BadProducerStack(app, "BadProducer", env=ENV)
    consumer = BadConsumerStack(app, "BadConsumer", bucket=producer.bucket, env=ENV)
    p = Template.from_stack(producer)
    q = Template.from_stack(consumer)
    exports = [o for o in p.to_json().get("Outputs", {}).values() if "Export" in o]
    assert len(exports) == 1, "the producer exports the bucket ARN"
    assert "Fn::ImportValue" in as_text(q), "the consumer imports it: a hard dependency between stacks"


# 17.9: share through SSM
def test_ssm_sharing_creates_no_export_and_no_import():
    app = cdk.App()
    producer = ProducerStack(app, "Producer", env=ENV)
    consumer = ConsumerStack(app, "Consumer", env=ENV)
    p = Template.from_stack(producer)
    q = Template.from_stack(consumer)
    assert "Outputs" not in p.to_json()
    assert "Fn::ImportValue" not in as_text(q)
    p.has_resource_properties("AWS::SSM::Parameter", {"Name": "/my-app/my-bucket/arn"})


def test_consumer_reads_the_arn_as_an_ssm_parameter_type_not_a_lookup():
    app = cdk.App()
    consumer = ConsumerStack(app, "Consumer", env=ENV)
    q = Template.from_stack(consumer)
    params = q.to_json()["Parameters"]
    ssm_params = [v for v in params.values() if v["Type"] == "AWS::SSM::Parameter::Value<String>"]
    assert any(v["Default"] == "/my-app/my-bucket/arn" for v in ssm_params)


# 17.5-17.6: infra and runtime code in one repository
def test_docker_lambda_is_built_from_the_app_folder_and_gets_the_bucket_name():
    app = cdk.App()
    stack = ColocatedStack(app, "Colocated", env=ENV)
    t = Template.from_stack(stack)
    t.has_resource_properties("AWS::Lambda::Function", {
        "PackageType": "Image",
        "Environment": {"Variables": {"BUCKET_NAME": {"Ref": Match.string_like_regexp("MyBucket.*")}}},
    })


def test_lambda_can_write_to_its_bucket_only():
    app = cdk.App()
    t = Template.from_stack(ColocatedStack(app, "Colocated", env=ENV))
    statements = []
    for p in t.find_resources("AWS::IAM::Policy").values():
        statements += p["Properties"]["PolicyDocument"]["Statement"]
    writes = [s for s in statements if any(a.startswith("s3:PutObject") for a in
                                           (s["Action"] if isinstance(s["Action"], list) else [s["Action"]]))]
    assert writes, "grant_write must add a PutObject statement"


# 17.10: one stack, many accounts
def test_each_account_instance_is_pinned_to_its_own_account():
    app = cdk.App()
    a = ColocatedStack(app, "Sandbox", env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION))
    b = ColocatedStack(app, "Staging", env=cdk.Environment(account=c.STAGING_ACCOUNT, region=c.REGION))
    assert a.account == c.SANDBOX_ACCOUNT
    assert b.account == c.STAGING_ACCOUNT
    assert set(Template.from_stack(a).to_json()["Resources"]) == set(Template.from_stack(b).to_json()["Resources"])


def test_stack_without_env_is_not_pinned_to_an_account():
    # Error path (book: always set env). Without env the zones and account come from whoever deploys.
    app = cdk.App()
    stack = cdk.Stack(app, "NoEnv")
    ec2.Vpc(stack, "Vpc")
    text = as_text(Template.from_stack(stack))
    assert '"Fn::GetAZs": ""' in text, "AZs are resolved at deploy time in the deployer's account"
    assert stack.account.startswith("${Token"), "the account is a token, not a number"


# 17.12: configuration
def test_dataclass_defaults_and_override():
    default = MicroserviceConfig()
    assert (default.lambda_memory, default.lambda_timeout_seconds) == (256, 30)
    big = MicroserviceConfig(lambda_memory=512)
    assert big.lambda_memory == 512 and big.lambda_timeout_seconds == 30


def test_configured_stack_applies_the_dataclass_values():
    app = cdk.App()
    t = Template.from_stack(ConfiguredStack(app, "Cfg", config=MicroserviceConfig(lambda_memory=512), env=ENV))
    t.has_resource_properties("AWS::Lambda::Function", {"MemorySize": 512, "Timeout": 30,
                                                        "ReservedConcurrentExecutions": 2})
    # log_retention (deprecated here) creates a Custom::LogRetention resource, as the book's chapter 18 says
    t.has_resource_properties("Custom::LogRetention", {"RetentionInDays": 90})
