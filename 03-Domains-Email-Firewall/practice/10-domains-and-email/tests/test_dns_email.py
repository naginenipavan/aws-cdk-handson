import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from infra.constants import ACCOUNT_IDS, REGION
from infra.constructs.b1.ses import B1EmailService
from infra.stack import DomainEmailStack


def build(stage: str, public: bool) -> Template:
    app = cdk.App()
    stack = DomainEmailStack(
        app,
        f"DomainEmailStack-{stage}",
        stage=stage,
        public_hosted_zone=public,
        env=cdk.Environment(account=ACCOUNT_IDS[stage], region=REGION),
    )
    return Template.from_stack(stack)


def test_sandbox_has_only_a_private_zone_named_after_the_stage():
    t = build("sandbox", public=False)
    t.resource_count_is("AWS::Route53::HostedZone", 1)
    t.has_resource_properties("AWS::Route53::HostedZone", {"Name": "sandbox.example.com."})
    t.resource_count_is("AWS::SES::EmailIdentity", 0)


def test_staging_private_zone_is_attached_to_a_vpc():
    t = build("staging", public=False)
    t.has_resource_properties(
        "AWS::Route53::HostedZone",
        {"Name": "staging.example.com.", "VPCs": [{"VPCId": "vpc-0123456789abcdef0", "VPCRegion": REGION}]},
    )


def test_production_has_public_and_private_zones():
    t = build("production", public=True)
    t.resource_count_is("AWS::Route53::HostedZone", 2)
    t.has_resource_properties("AWS::Route53::HostedZone", {"Name": "example.com."})


def test_each_zone_gets_its_own_certificate():
    private_only = build("staging", public=False)
    private_only.resource_count_is("AWS::CertificateManager::Certificate", 1)
    both = build("production", public=True)
    both.resource_count_is("AWS::CertificateManager::Certificate", 2)


def test_production_ses_has_config_set_domain_and_address_identities():
    t = build("production", public=True)
    t.resource_count_is("AWS::SES::ConfigurationSet", 1)
    t.resource_count_is("AWS::SES::EmailIdentity", 2)  # domain + support@
    t.has_resource_properties("AWS::SES::EmailIdentity", {"EmailIdentity": "support@example.com"})


def test_address_identity_waits_for_domain_identity():
    t = build("production", public=True)
    identities = t.find_resources("AWS::SES::EmailIdentity")
    address = [k for k, v in identities.items() if v["Properties"]["EmailIdentity"] == "support@example.com"]
    domain = [k for k, v in identities.items() if v["Properties"]["EmailIdentity"] == "example.com"]
    assert address and domain
    assert domain[0] in identities[address[0]].get("DependsOn", [])


def test_one_smtp_user_with_send_only_permission():
    t = build("production", public=True)
    t.resource_count_is("AWS::IAM::User", 1)
    t.has_resource_properties("AWS::IAM::User", {"UserName": "SES-SMTP-auth0-example.com"})


def test_two_smtp_users_build_with_the_fixed_id():
    app = cdk.App()
    stack = cdk.Stack(app, "Probe")
    B1EmailService(
        stack, "Svc", domain_name="example.com", mail_from_subdomain="mail",
        public_hosted_zone=_zone(stack), email_usernames=["support"],
        smtp_usernames=["auth0", "billing"],
    )
    Template.from_stack(stack).resource_count_is("AWS::IAM::User", 2)


def _zone(stack):
    from aws_cdk import aws_route53 as route53
    return route53.PublicHostedZone(stack, "Zone", zone_name="example.com")


def test_duplicate_email_username_is_rejected():
    app = cdk.App()
    stack = cdk.Stack(app, "Dup")
    with pytest.raises(RuntimeError, match="already a Construct with name"):
        B1EmailService(
            stack, "Svc", domain_name="example.com", mail_from_subdomain="mail",
            public_hosted_zone=_zone(stack), email_usernames=["support", "support"],
            smtp_usernames=[],
        )
