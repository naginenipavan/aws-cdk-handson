import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from infra.stack import FirewallStack


def build() -> Template:
    app = cdk.App()
    stack = FirewallStack(app, "Firewall", env=cdk.Environment(account="333333333333", region="us-east-1"))
    return Template.from_stack(stack)


def test_one_cloudfront_web_acl_with_allow_by_default():
    t = build()
    t.resource_count_is("AWS::WAFv2::WebACL", 1)
    t.has_resource_properties(
        "AWS::WAFv2::WebACL",
        {"Scope": "CLOUDFRONT", "DefaultAction": {"Allow": {}}},
    )


def test_five_rules_with_unique_priorities_0_to_4():
    rules = list(build().find_resources("AWS::WAFv2::WebACL").values())[0]["Properties"]["Rules"]
    assert sorted(r["Priority"] for r in rules) == [0, 1, 2, 3, 4]


def test_throttle_rule_limits_each_ip_to_2000_requests():
    t = build()
    t.has_resource_properties(
        "AWS::WAFv2::WebACL",
        {"Rules": Match.array_with([
            Match.object_like({
                "Name": "Custom-Throttle",
                "Action": {"Block": {}},
                "Statement": {"RateBasedStatement": {"Limit": 2000, "AggregateKeyType": "IP"}},
            })
        ])},
    )


def test_four_aws_managed_rule_groups_are_used():
    t = build()
    names = sorted(
        r["Statement"]["ManagedRuleGroupStatement"]["Name"]
        for r in list(t.find_resources("AWS::WAFv2::WebACL").values())[0]["Properties"]["Rules"]
        if "ManagedRuleGroupStatement" in r["Statement"]
    )
    assert names == [
        "AWSManagedRulesAmazonIpReputationList",
        "AWSManagedRulesCommonRuleSet",
        "AWSManagedRulesKnownBadInputsRuleSet",
        "AWSManagedRulesSQLiRuleSet",
    ]


def test_web_acl_arn_is_exported_to_ssm():
    t = build()
    t.has_resource_properties(
        "AWS::SSM::Parameter",
        {"Name": "/platform/firewall/cloudfront/web-acl/arn"},
    )
