import ipaddress

from constructs import Construct
from aws_cdk import Tags
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk import Stack
from aws_cdk import aws_ram as ram

DUMMY_PREFIX = "dummy-value-for-"


def resolver_ip(vpc_cidr: str) -> str:
    """Amazon's DNS resolver for a VPC is the base address + 2 (x.x.x.2)."""
    try:
        network = ipaddress.ip_network(vpc_cidr, strict=False)
    except ValueError as exc:
        raise ValueError(f"not a valid CIDR: {vpc_cidr!r}") from exc
    return str(network.network_address + 2)


class B2Vpn(Construct):
    """Centralized AWS Client VPN with SSO (SAML) login and a self-service portal"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.Vpc,
        cidr_block: str,
        server_certificate_arn: str,
        sso_vpn_group_id: str,
    ) -> None:
        super().__init__(scope, id)

        client_vpn_saml = iam.SamlProvider(
            scope=self, id="ClientVpnProvider",
            metadata_document=iam.SamlMetadataDocument.from_file("./infra/constructs/b2/saml/client_vpn.xml"),
        )
        self_service_saml = iam.SamlProvider(
            scope=self, id="VpnSelfServiceProvider",
            metadata_document=iam.SamlMetadataDocument.from_file("./infra/constructs/b2/saml/vpn_self_service.xml"),
        )

        security_group = ec2.SecurityGroup(
            scope=self, id="SecurityGroup", vpc=vpc, allow_all_outbound=True,
            description="VPN Security Group",
        )
        Tags.of(security_group).add(key="Name", value="VPN Security Group")

        self.client_vpn = vpc.add_client_vpn_endpoint(
            id="ClientVpn",
            description="VPN Client to access private resources",
            # Clients get addresses from here: it must not overlap any VPC or the client's own network
            cidr="192.168.0.0/18",
            server_certificate_arn=server_certificate_arn,
            self_service_portal=True,
            authorize_all_users_to_vpc_cidr=False,
            user_based_authentication=ec2.ClientVpnUserBasedAuthentication.federated(
                saml_provider=client_vpn_saml,
                self_service_saml_provider=self_service_saml,
            ),
            split_tunnel=True,
            session_timeout=ec2.ClientVpnSessionTimeout.TEN_HOURS,
            security_groups=[security_group],
            vpc_subnets=ec2.SubnetSelection(subnet_group_name="VpnSubnet"),
            client_login_banner="This VPN connection expires in 10 hours.",
            dns_servers=[resolver_ip(cidr_block)],
        )
        Tags.of(self.client_vpn).add(key="Name", value="Client VPN")

        # Only the VPN SSO group may connect, and only to the 10.0.0.0/8 network
        self.client_vpn.add_authorization_rule(
            id="AllowVpnAccess",
            description="Allow access to all VPCs",
            cidr="10.0.0.0/8",
            group_id=sso_vpn_group_id,
        )

        for subnet in vpc.select_subnets(subnet_group_name="VpnSubnet").subnets:
            self.client_vpn.add_route(
                id=f"VpnRoute{subnet.node.id}",
                cidr="10.0.0.0/8",
                target=ec2.ClientVpnRouteTarget.subnet(subnet=subnet),
            )


class B2SharedTgw(Construct):
    """Transit Gateway in the management account, shared with the organization through RAM"""

    def __init__(self, scope: Construct, id: str, *, organization_arn: str) -> None:
        super().__init__(scope, id)

        self.transit_gateway = ec2.CfnTransitGateway(
            scope=self, id="TransitGateway",
            description="Allow connection to all other accounts in the Organization",
            auto_accept_shared_attachments="enable",
        )

        stack = Stack.of(self)
        ram.CfnResourceShare(
            scope=self, id="Share",
            name="transit-gateway-share",
            allow_external_principals=False,
            principals=[organization_arn],
            resource_arns=[
                f"arn:{stack.partition}:ec2:{stack.region}:{stack.account}:transit-gateway/{self.transit_gateway.ref}"
            ],
        )


class B2SharedTgwAttachment(Construct):
    """Attach a VPC's subnets to the shared Transit Gateway and route 10.0.0.0/8 through it"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        vpc: ec2.Vpc,
        subnets: list[ec2.ISubnet],
        transit_gateway_id: str,
    ) -> None:
        super().__init__(scope, id)

        # The book's placeholder: skip the attachment until the real ID is set
        if transit_gateway_id.startswith(DUMMY_PREFIX):
            return

        attachment = ec2.CfnTransitGatewayAttachment(
            scope=self, id="TransitGatewayAttachment",
            transit_gateway_id=transit_gateway_id,
            vpc_id=vpc.vpc_id,
            subnet_ids=[s.subnet_id for s in subnets],
        )

        for subnet in subnets:
            route = ec2.CfnRoute(
                scope=self, id=f"Route{subnet.node.id}",
                route_table_id=subnet.route_table.route_table_id,
                destination_cidr_block="10.0.0.0/8",
                transit_gateway_id=transit_gateway_id,
            )
            route.add_dependency(attachment)
