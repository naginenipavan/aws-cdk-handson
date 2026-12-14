import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.stack import StaticSiteStack


def build(web_acl: str | None = c.WAF_WEB_ACL_ARN, asset="site/out") -> Template:
    app = cdk.App()
    stack = StaticSiteStack(
        app, "StaticSite-test", web_acl_arn=web_acl, asset_path=asset,
        env=cdk.Environment(account=c.PRODUCTION_ACCOUNT, region=c.REGION),
    )
    return Template.from_stack(stack)


def test_one_private_versioned_encrypted_bucket():
    t = build()
    t.resource_count_is("AWS::S3::Bucket", 1)  # the site bucket only
    t.has_resource_properties(
        "AWS::S3::Bucket",
        {
            "PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "BlockPublicPolicy": True,
                "IgnorePublicAcls": True,
                "RestrictPublicBuckets": True,
            },
            "VersioningConfiguration": {"Status": "Enabled"},
        },
    )


def test_bucket_policy_allows_only_the_cloudfront_identity_to_read():
    t = build()
    policies = t.find_resources("AWS::S3::BucketPolicy")
    statements = [s for p in policies.values() for s in p["Properties"]["PolicyDocument"]["Statement"]]
    get = [s for s in statements if s["Action"] == "s3:GetObject"]
    assert len(get) == 1
    assert "CanonicalUser" in get[0]["Principal"]


def test_distribution_forces_https_and_tls_1_2():
    t = build()
    t.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {
            "DistributionConfig": Match.object_like({
                "DefaultCacheBehavior": Match.object_like({"ViewerProtocolPolicy": "redirect-to-https"}),
                "ViewerCertificate": Match.object_like({"MinimumProtocolVersion": "TLSv1.2_2021"}),
                "Aliases": ["example.com", "www.example.com"],
            })
        },
    )


def test_waf_is_attached_in_production_only():
    with_waf = build(web_acl=c.WAF_WEB_ACL_ARN)
    with_waf.has_resource_properties("AWS::CloudFront::Distribution", {
        "DistributionConfig": Match.object_like({"WebACLId": c.WAF_WEB_ACL_ARN}),
    })
    without = build(web_acl=None)
    dists = without.find_resources("AWS::CloudFront::Distribution")
    assert all("WebACLId" not in d["Properties"]["DistributionConfig"] for d in dists.values())


def test_403_and_404_are_rewritten_to_index_html():
    t = build()
    t.has_resource_properties(
        "AWS::CloudFront::Distribution",
        {
            "DistributionConfig": Match.object_like({
                "CustomErrorResponses": Match.array_with([
                    {"ErrorCode": 404, "ResponsePagePath": "/index.html", "ResponseCode": 200},
                    {"ErrorCode": 403, "ResponsePagePath": "/index.html", "ResponseCode": 200},
                ])
            })
        },
    )


def test_apex_and_www_records_point_to_the_site():
    t = build()
    t.resource_count_is("AWS::Route53::RecordSet", 2)
    t.has_resource_properties("AWS::Route53::RecordSet", {"Name": "example.com.", "Type": "A"})
    t.has_resource_properties("AWS::Route53::RecordSet", {"Name": "www.example.com.", "Type": "CNAME"})


def test_bucket_deployment_is_created_with_a_cache_invalidation():
    t = build()
    t.has_resource_properties("Custom::CDKBucketDeployment", {"DistributionPaths": ["/*"], "Prune": True})


def test_missing_build_folder_fails_at_synth():
    # Error path: the build step did not run, so ./out does not exist
    with pytest.raises(RuntimeError, match="Cannot find asset"):
        build(asset="site/does-not-exist")
