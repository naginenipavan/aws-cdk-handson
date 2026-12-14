import json

import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.constructs.b1.alarmed_function import B1ProblemFunction
from infra.stack import CodingStack

ENV = cdk.Environment(account=c.ACCOUNT, region=c.REGION)


def build(**kwargs) -> Template:
    app = cdk.App()
    return Template.from_stack(CodingStack(app, "Coding-test", env=ENV, **kwargs))


def resources(t: Template, kind: str) -> dict:
    return t.find_resources(kind)


# 18.1.1 / 18.1.2: names
def test_parameter_name_is_agnostic_of_stage_and_region(template):
    names = [p["Properties"]["Name"] for p in resources(template, "AWS::SSM::Parameter").values()]
    assert "/s3/my-bucket/bucket-name" in names
    assert not any(c.REGION in n or "sandbox" in n or "production" in n for n in names)


def test_parameter_name_follows_the_hierarchy(template):
    template.has_resource_properties("AWS::SSM::Parameter", {"Name": "/s3/my-bucket/bucket-name"})


# 18.3.4: explicit arguments
def test_explicit_bucket_states_its_security_settings(template):
    template.has_resource_properties("AWS::S3::Bucket", {
        "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True, "BlockPublicPolicy": True,
            "IgnorePublicAcls": True, "RestrictPublicBuckets": True,
        },
        "VersioningConfiguration": {"Status": "Enabled"},
        "BucketEncryption": Match.object_like({"ServerSideEncryptionConfiguration": Match.any_value()}),
        "OwnershipControls": {"Rules": [{"ObjectOwnership": "BucketOwnerEnforced"}]},
    })


# 18.2.2: logical IDs
def test_dashes_are_removed_from_logical_ids(template):
    logical = list(template.to_json()["Resources"])
    assert any(k.startswith("thisbuckethasanawfullogicalid") for k in logical)


def test_pascal_case_logical_id_is_kept(template):
    logical = list(template.to_json()["Resources"])
    assert "MyBucketF68F3FF0" in logical  # the book's example id for MyBucket in a stack


# 18.2.1: no physical names
def test_security_group_has_no_hardcoded_name(template):
    groups = list(resources(template, "AWS::EC2::SecurityGroup").values())
    assert groups, "the security group exists"
    assert all("GroupName" not in g["Properties"] for g in groups)


# 18.2.3: tags cascade from the stack
def test_stack_tags_reach_child_resources(template):
    buckets = list(resources(template, "AWS::S3::Bucket").values())
    assert any({"Key": "owner", "Value": "backend"} in b["Properties"].get("Tags", []) for b in buckets)


# 18.3.5: alarms live in the construct
def test_lambda_error_alarm_fires_on_any_error_and_notifies_sns(template):
    template.has_resource_properties("AWS::CloudWatch::Alarm", {
        "Threshold": 0,
        "ComparisonOperator": "GreaterThanThreshold",
        "EvaluationPeriods": 1,
        "AlarmActions": Match.any_value(),
    })


# 18.4.1 / 18.4.2: stateful resources
def test_stateful_bucket_keeps_its_logical_id(template):
    assert "MyBucketF68F3FF0" in template.to_json()["Resources"]


def test_stateful_bucket_is_retained_on_delete(template):
    buckets = {k: v for k, v in resources(template, "AWS::S3::Bucket").items() if k == "MyBucketF68F3FF0"}
    assert buckets["MyBucketF68F3FF0"]["DeletionPolicy"] == "Retain"


# 18.3.6: arguments, not environment variables
def test_construct_takes_its_configuration_as_arguments(monkeypatch):
    monkeypatch.setenv("LAMBDA_MEMORY_SIZE", "999")  # must not matter any more
    t = build(memory_size=512)
    t.has_resource_properties("AWS::Lambda::Function", {"MemorySize": 512})


def test_problem_construct_fails_when_its_environment_variable_is_missing(monkeypatch):
    # The book's "problem" pattern: int(os.getenv(...)) with no variable set raises TypeError
    monkeypatch.delenv("LAMBDA_MEMORY_SIZE", raising=False)
    app = cdk.App()
    stack = cdk.Stack(app, "Problem", env=ENV)
    with pytest.raises(TypeError):
        B1ProblemFunction(stack, "Problem")


# 18.6.2: termination protection
def test_stack_has_termination_protection():
    stack = CodingStack(cdk.App(), "TP", env=ENV)
    assert stack.termination_protection is True


# 18.6.1: grants, not hand-written policies
def test_grant_read_adds_only_read_actions_on_the_bucket():
    t = build()
    statements = []
    for p in t.find_resources("AWS::IAM::Policy").values():
        statements += p["Properties"]["PolicyDocument"]["Statement"]
    actions = set()
    for s in statements:
        a = s["Action"] if isinstance(s["Action"], list) else [s["Action"]]
        actions.update(a)
    assert "s3:GetObject*" in actions
    assert not any(a in ("s3:*", "*") or a.startswith("s3:Put") or a.startswith("s3:Delete") for a in actions)


# 18.6.3: log retention
def test_explicit_log_group_sets_retention(template):
    # An explicit LogGroup with retention is preferred over the deprecated log_retention argument,
    # which creates a Custom::LogRetention resource instead.
    template.has_resource_properties("AWS::Logs::LogGroup", {"RetentionInDays": 30})


# 18.5.3: value_for_string_parameter creates a parameter reference, not a lookup
def test_parameter_read_is_a_template_parameter_not_a_lookup():
    t = build()
    params = t.to_json().get("Parameters", {})
    assert any(v["Type"] == "AWS::SSM::Parameter::Value<String>" for v in params.values())


# 18.5.2: the fixture passes the committed context into the test
def test_committed_context_is_loaded_by_the_fixture(context):
    assert "availability-zones:account=111111111111:region=us-east-1" in context


def test_template_fixture_is_deterministic(template, context):
    assert "Fn::GetAZs" not in json.dumps(template.to_json())  # zones come from the committed context
