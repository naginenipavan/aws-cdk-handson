import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template

from infra.constants import ACCOUNT_IDS, AwsStage
from infra.stack import PlatformStack

CONTEXT = {
    "availability-zones:account=222222222222:region=us-east-1": ["us-east-1a", "us-east-1b"],
    "availability-zones:account=333333333333:region=us-east-1": ["us-east-1a", "us-east-1b", "us-east-1c"],
}


def build(stage: AwsStage, cidr="10.80.0.0/16", max_azs=2, nat=0) -> Template:
    app = cdk.App(context=CONTEXT)
    stack = PlatformStack(
        app,
        f"Platform-{stage}",
        stage=stage,
        cidr_block=cidr,
        max_azs=max_azs,
        nat_gateways=nat,
        env=cdk.Environment(account=ACCOUNT_IDS[AwsStage.STAGING], region="us-east-1"),
    )
    return Template.from_stack(stack)


def test_stage_name_is_exported_to_ssm():
    t = build(AwsStage.STAGING)
    t.has_resource_properties(
        "AWS::SSM::Parameter",
        {"Name": "/platform/stage", "Value": "staging"},
    )


def test_kms_key_has_rotation_enabled():
    t = build(AwsStage.STAGING)
    t.has_resource_properties("AWS::KMS::Key", {"EnableKeyRotation": True})


def test_sandbox_oidc_trusts_any_branch_others_do_not():
    sandbox = build(AwsStage.SANDBOX)
    staging = build(AwsStage.STAGING)
    subs_sandbox = str(sandbox.find_resources("AWS::IAM::Role"))
    subs_staging = str(staging.find_resources("AWS::IAM::Role"))
    assert "repo:your-org/*:*" in subs_sandbox
    assert "repo:your-org/*:*" not in subs_staging
    assert "repo:your-org/*:environment:staging" in subs_staging


def test_cloudtrail_is_multi_region_with_validation():
    t = build(AwsStage.STAGING)
    t.has_resource_properties(
        "AWS::CloudTrail::Trail",
        {"IsMultiRegionTrail": True, "EnableLogFileValidation": True},
    )


def test_access_logs_bucket_blocks_public_access():
    t = build(AwsStage.STAGING)
    buckets = t.find_resources("AWS::S3::Bucket", {
        "Properties": {"AccessControl": "LogDeliveryWrite"},
    })
    assert len(buckets) == 1
    (props,) = [v["Properties"] for v in buckets.values()]
    assert props["PublicAccessBlockConfiguration"] == {
        "BlockPublicAcls": True,
        "BlockPublicPolicy": True,
        "IgnorePublicAcls": True,
        "RestrictPublicBuckets": True,
    }


def test_vpc_uses_the_cidr_and_eight_subnets_for_two_azs():
    t = build(AwsStage.STAGING)
    t.has_resource_properties("AWS::EC2::VPC", {"CidrBlock": "10.80.0.0/16"})
    # 2 AZs x (public, private, isolated, vpn) = 8 subnets
    t.resource_count_is("AWS::EC2::Subnet", 8)


def test_alarm_topics_exist_everywhere_but_subscribe_only_in_production():
    staging = build(AwsStage.STAGING)
    staging.resource_count_is("AWS::SNS::Topic", 2)
    staging.resource_count_is("AWS::SNS::Subscription", 0)

    prod = build(AwsStage.PRODUCTION, cidr="10.16.0.0/16", max_azs=3, nat=1)
    prod.resource_count_is("AWS::SNS::Topic", 2)
    prod.resource_count_is("AWS::SNS::Subscription", 2)


def test_billing_alarm_threshold_is_200_usd():
    t = build(AwsStage.STAGING)
    t.has_resource_properties(
        "AWS::CloudWatch::Alarm",
        {"Threshold": 200, "MetricName": "EstimatedCharges", "Namespace": "AWS/Billing"},
    )


def test_cidr_too_small_for_subnet_plan_is_rejected():
    # A /24 cannot hold a /21 public subnet, so synth must fail (exact CDK message checked)
    with pytest.raises(Exception, match="exceeds remaining space"):
        build(AwsStage.STAGING, cidr="10.80.0.0/24", max_azs=2, nat=0)
