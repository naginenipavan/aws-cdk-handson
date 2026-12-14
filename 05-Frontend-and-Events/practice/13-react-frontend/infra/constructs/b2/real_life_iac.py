from constructs import Construct
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_s3 as s3

from infra.constructs.b1.static_site import B1StaticSite


class B2ExampleStaticSite(Construct):
    """Static site for the example domain (book: real-life-iac.com)"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        domain_name: str,
        hosted_zone: route53.IHostedZone,
        certificate: acm.ICertificate,
        access_logs_bucket: s3.IBucket,
        web_acl_arn: str | None,
        asset_path: str,
    ) -> None:
        super().__init__(scope, id)

        B1StaticSite(
            scope=self,
            id="StaticSite",
            domain_name=domain_name,
            asset_path=asset_path,
            hosted_zone=hosted_zone,
            certificate=certificate,
            access_logs_bucket=access_logs_bucket,
            web_acl_arn=web_acl_arn,
            root_object="index.html",
            error_responses=[
                cloudfront.ErrorResponse(http_status=404, response_http_status=200, response_page_path="/index.html"),
                cloudfront.ErrorResponse(http_status=403, response_http_status=200, response_page_path="/index.html"),
            ],
        )
