from typing import Optional

from constructs import Construct
from aws_cdk import Duration, RemovalPolicy
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_cloudfront as cloudfront
from aws_cdk import aws_cloudfront_origins as origins
from aws_cdk import aws_iam as iam
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_route53_targets as targets
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy


class B1StaticSite(Construct):
    """
    S3 static site behind CloudFront.

    The bucket is private. CloudFront reads it through an Origin Access Identity.
    The book reads the hosted zone, certificate, WAF ACL and log bucket from SSM;
    here they are passed in as arguments (see the README).
    """

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        domain_name: str,
        asset_path: str,
        hosted_zone: route53.IHostedZone,
        certificate: acm.ICertificate,
        access_logs_bucket: s3.IBucket,
        web_acl_arn: Optional[str] = None,
        root_object: str = "index.html",
        error_responses: Optional[list[cloudfront.ErrorResponse]] = None,
    ) -> None:
        super().__init__(scope, id)

        self.cloudfront_oai = cloudfront.OriginAccessIdentity(scope=self, id="CloudfrontOai")

        self.bucket = s3.Bucket(
            scope=self,
            id="Bucket",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            server_access_logs_bucket=access_logs_bucket,
            server_access_logs_prefix=f"S3Logs/StaticSite/{domain_name}/",
            removal_policy=RemovalPolicy.RETAIN,
        )

        self.bucket.add_lifecycle_rule(
            abort_incomplete_multipart_upload_after=Duration.days(1),
            noncurrent_version_expiration=Duration.days(30),
        )

        # Only the CloudFront identity may read objects
        self.bucket.add_to_resource_policy(
            permission=iam.PolicyStatement(
                actions=["s3:GetObject"],
                resources=[self.bucket.arn_for_objects("*")],
                principals=[
                    iam.CanonicalUserPrincipal(
                        self.cloudfront_oai.cloud_front_origin_access_identity_s3_canonical_user_id
                    )
                ],
            )
        )

        self.distribution = cloudfront.Distribution(
            scope=self,
            id="Distribution",
            certificate=certificate,
            default_root_object=root_object,
            domain_names=[hosted_zone.zone_name, f"www.{hosted_zone.zone_name}"],
            minimum_protocol_version=cloudfront.SecurityPolicyProtocol.TLS_V1_2_2021,
            error_responses=error_responses or [],
            enable_logging=True,
            web_acl_id=web_acl_arn,
            log_bucket=access_logs_bucket,
            log_file_prefix=f"CloudFrontDistributionLogs/{domain_name}/",
            log_includes_cookies=True,
            default_behavior=cloudfront.BehaviorOptions(
                origin=origins.S3Origin(
                    bucket=self.bucket,
                    origin_access_identity=self.cloudfront_oai,
                    connection_timeout=Duration.seconds(2),
                ),
                compress=True,
                cache_policy=cloudfront.CachePolicy.CACHING_OPTIMIZED,
                allowed_methods=cloudfront.AllowedMethods.ALLOW_GET_HEAD_OPTIONS,
                viewer_protocol_policy=cloudfront.ViewerProtocolPolicy.REDIRECT_TO_HTTPS,
            ),
        )

        route53.ARecord(
            scope=self,
            id="ARecord",
            record_name=hosted_zone.zone_name,
            target=route53.RecordTarget.from_alias(targets.CloudFrontTarget(self.distribution)),
            zone=hosted_zone,
        )

        route53.CnameRecord(
            scope=self,
            id="CnameRecord",
            domain_name=hosted_zone.zone_name,
            record_name=f"www.{hosted_zone.zone_name}",
            zone=hosted_zone,
        )

        # Uploads the build output and invalidates the CloudFront cache
        s3deploy.BucketDeployment(
            scope=self,
            id="BucketDeployment",
            sources=[s3deploy.Source.asset(asset_path)],
            destination_bucket=self.bucket,
            distribution=self.distribution,
            distribution_paths=["/*"],
            prune=True,
        )
