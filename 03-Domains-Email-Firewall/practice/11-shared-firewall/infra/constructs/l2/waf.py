"""
Small L2 layer over the WAFv2 L1 construct (CfnWebACL).
Only what this chapter needs: managed rule groups, a rate rule, and a Web ACL.
"""

from enum import StrEnum
from typing import Optional

from aws_cdk import aws_wafv2 as wafv2
from constructs import Construct


class WebAclAction(StrEnum):
    """Enum to hold Web ACL actions"""

    ALLOW = "allow"
    BLOCK = "block"


class WebAclScope(StrEnum):
    """Enum to hold Web ACL scopes"""

    CLOUDFRONT = "CLOUDFRONT"


class AwsManagedRule(StrEnum):
    """Enum to hold AWS managed rule group names"""

    IP_REPUTATION_LIST = "AWSManagedRulesAmazonIpReputationList"
    COMMON_RULE_SET = "AWSManagedRulesCommonRuleSet"
    KNOWN_BAD_INPUTS_RULE_SET = "AWSManagedRulesKnownBadInputsRuleSet"
    SQLI_RULE_SET = "AWSManagedRulesSQLiRuleSet"


class WebAclAwsRule(wafv2.CfnWebACL.RuleProperty):
    """A rule that runs an AWS managed rule group"""

    def __init__(
        self,
        name: AwsManagedRule,
        priority: int,
        excluded_rules: Optional[list[str]] = None,
    ) -> None:
        excluded_rules = excluded_rules or []

        super().__init__(
            name=f"AWS-{name}",
            priority=priority,
            override_action=wafv2.CfnWebACL.OverrideActionProperty(none={}),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name=f"AWS-{name}",
                sampled_requests_enabled=True,
            ),
            statement=wafv2.CfnWebACL.StatementProperty(
                managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                    excluded_rules=[{"name": rule_name} for rule_name in excluded_rules],
                    name=name,
                    vendor_name="AWS",
                )
            ),
        )


class ThrottleStatement(wafv2.CfnWebACL.StatementProperty):
    """Rate-based statement: limit requests per source IP in a 5-minute window"""

    def __init__(self, rate_limit: int) -> None:
        super().__init__(
            rate_based_statement=wafv2.CfnWebACL.RateBasedStatementProperty(
                limit=rate_limit,
                aggregate_key_type="IP",
            ),
        )


class WebAclCustomRule(wafv2.CfnWebACL.RuleProperty):
    """A custom rule that blocks when its statement matches"""

    def __init__(self, name: str, priority: int, statement: wafv2.CfnWebACL.StatementProperty) -> None:
        super().__init__(
            name=f"Custom-{name}",
            priority=priority,
            action=wafv2.CfnWebACL.RuleActionProperty(block={}),
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name=f"Custom-{name}",
                sampled_requests_enabled=True,
            ),
            statement=statement,
        )


class WebAcl(wafv2.CfnWebACL):
    """Web ACL (WAFv2) for CloudFront"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        metric_name: str,
        web_acl_scope: WebAclScope,
        default_action: WebAclAction = WebAclAction.ALLOW,
        rules: Optional[list[WebAclAwsRule | WebAclCustomRule]] = None,
    ) -> None:
        # CfnWebACL's first keyword `scope_` is the CONSTRUCT scope;
        # its `scope` keyword is the WAF scope (CLOUDFRONT or REGIONAL).
        super().__init__(
            scope_=scope,
            id=id,
            default_action={default_action: {}},
            scope=web_acl_scope,
            visibility_config={
                "sampledRequestsEnabled": True,
                "cloudWatchMetricsEnabled": True,
                "metricName": metric_name,
            },
            rules=rules,
        )

    @property
    def web_acl_arn(self) -> str:
        """Return the Web ACL ARN"""
        return self.attr_arn
