from constructs import Construct
from aws_cdk import aws_ssm as ssm

from infra.constructs.l2.waf import (
    AwsManagedRule,
    ThrottleStatement,
    WebAcl,
    WebAclAction,
    WebAclAwsRule,
    WebAclCustomRule,
    WebAclScope,
)


class B2CloudfrontFirewall(Construct):
    """One Web ACL shared by every CloudFront distribution in the account"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        self.web_acl = WebAcl(
            scope=self,
            id="WebAcl",
            metric_name="cloudfront",
            web_acl_scope=WebAclScope.CLOUDFRONT,
            default_action=WebAclAction.ALLOW,
            rules=[
                WebAclCustomRule(
                    name="Throttle",
                    priority=0,
                    statement=ThrottleStatement(rate_limit=2000),
                ),
                WebAclAwsRule(name=AwsManagedRule.IP_REPUTATION_LIST, priority=1),
                WebAclAwsRule(name=AwsManagedRule.COMMON_RULE_SET, priority=2),
                WebAclAwsRule(name=AwsManagedRule.KNOWN_BAD_INPUTS_RULE_SET, priority=3),
                WebAclAwsRule(name=AwsManagedRule.SQLI_RULE_SET, priority=4),
            ],
        )

        ssm.StringParameter(
            scope=self,
            id="WebAclArn",
            string_value=self.web_acl.web_acl_arn,
            description="CloudFront Web ACL ARN",
            parameter_name="/platform/firewall/cloudfront/web-acl/arn",
        )
