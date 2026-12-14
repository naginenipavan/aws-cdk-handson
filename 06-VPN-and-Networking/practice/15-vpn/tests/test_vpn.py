import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template

from infra import constants as c
from infra.constructs.b2.vpn import resolver_ip
from infra.stack import VpnStack


def build(create_vpn: bool, tgw: str = c.DUMMY_TGW_ID) -> Template:
    app = cdk.App()
    stack = VpnStack(
        app, "Vpn-test", create_vpn=create_vpn, cidr_block="10.144.0.0/16",
        server_certificate_arn=c.SERVER_CERTIFICATE_ARN, sso_vpn_group_id=c.SSO_VPN_GROUP_ID,
        organization_arn=c.ORGANIZATION_ARN, transit_gateway_id=tgw,
        env=cdk.Environment(account=c.MANAGEMENT_ACCOUNT, region=c.REGION),
    )
    return Template.from_stack(stack)


def test_resolver_is_the_vpc_base_address_plus_two():
    assert resolver_ip("10.144.0.0/16") == "10.144.0.2"
    assert resolver_ip("10.80.5.0/24") == "10.80.5.2"


def test_resolver_rejects_a_bad_cidr():
    # Error path: a typo in the CIDR should fail at synth, not at connect time
    with pytest.raises(ValueError, match="not a valid CIDR"):
        resolver_ip("10.144.0.0/33")


def test_client_vpn_uses_saml_split_tunnel_and_a_ten_hour_session():
    t = build(create_vpn=True)
    t.has_resource_properties("AWS::EC2::ClientVpnEndpoint", {
        "ClientCidrBlock": "192.168.0.0/18",
        "AuthenticationOptions": [Match.object_like({"Type": "federated-authentication"})],
        "SplitTunnel": True,
        "SessionTimeoutHours": 10,
        "SelfServicePortal": "enabled",
        "DnsServers": ["10.144.0.2"],
    })


def test_client_vpn_authorizes_only_the_sso_group_to_ten_slash_eight():
    t = build(create_vpn=True)
    t.has_resource_properties("AWS::EC2::ClientVpnAuthorizationRule", {
        "TargetNetworkCidr": "10.0.0.0/8",
        "AccessGroupId": c.SSO_VPN_GROUP_ID,
    })


def test_two_saml_providers_are_created_from_the_metadata_files():
    t = build(create_vpn=True)
    t.resource_count_is("AWS::IAM::SAMLProvider", 2)


def test_shared_transit_gateway_is_shared_with_the_organization():
    t = build(create_vpn=True)
    t.resource_count_is("AWS::EC2::TransitGateway", 1)
    t.has_resource_properties("AWS::RAM::ResourceShare", {
        "Principals": [c.ORGANIZATION_ARN],
        "AllowExternalPrincipals": False,
    })


def tgw_routes(t: Template) -> dict:
    """The VPC makes its own routes too; count only the 10/8 routes that go to a Transit Gateway."""
    return {k: v for k, v in t.find_resources("AWS::EC2::Route").items()
            if "TransitGatewayId" in v["Properties"]}


def test_dummy_transit_gateway_id_skips_the_attachment_in_other_accounts():
    t = build(create_vpn=False, tgw=c.DUMMY_TGW_ID)
    t.resource_count_is("AWS::EC2::TransitGatewayAttachment", 0)
    assert tgw_routes(t) == {}


def test_real_transit_gateway_id_adds_attachment_and_routes_to_private_subnets():
    t = build(create_vpn=False, tgw=c.TGW_ID)
    t.resource_count_is("AWS::EC2::TransitGatewayAttachment", 1)
    routes = tgw_routes(t)
    assert len(routes) == 2  # one per PrivateSubnet (2 AZs), as the non-management branch attaches
    for r in routes.values():
        assert r["Properties"]["DestinationCidrBlock"] == "10.0.0.0/8"
        assert r["Properties"]["TransitGatewayId"] == c.TGW_ID
