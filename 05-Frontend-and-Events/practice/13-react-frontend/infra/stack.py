import aws_cdk as cdk
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_s3 as s3
from constructs import Construct

from infra import constants as c
from infra.constructs.b2.real_life_iac import B2ExampleStaticSite


class StaticSiteStack(cdk.Stack):
    """Static site stack. The WAF ACL is attached only when one is passed in (production)."""

    def __init__(self, scope: Construct, id: str, *, web_acl_arn: str | None, asset_path: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        hosted_zone = route53.HostedZone.from_hosted_zone_attributes(
            scope=self, id="HostedZone", hosted_zone_id=c.HOSTED_ZONE_ID, zone_name=c.DOMAIN,
        )
        certificate = acm.Certificate.from_certificate_arn(scope=self, id="Certificate", certificate_arn=c.CERTIFICATE_ARN)
        access_logs = s3.Bucket.from_bucket_arn(scope=self, id="AccessLogsBucket", bucket_arn=c.ACCESS_LOGS_BUCKET_ARN)

        B2ExampleStaticSite(
            scope=self,
            id="Site",
            domain_name=c.DOMAIN,
            hosted_zone=hosted_zone,
            certificate=certificate,
            access_logs_bucket=access_logs,
            web_acl_arn=web_acl_arn,
            asset_path=asset_path,
        )

        cdk.Tags.of(self).add(key="owner", value="Platform")
        cdk.Tags.of(self).add(key="repo", value="ch-frontend")
