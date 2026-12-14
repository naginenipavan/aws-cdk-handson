import aws_cdk as cdk
from aws_cdk import aws_ec2 as ec2
from constructs import Construct

from infra import constants as c
from infra.constructs.b2.vpn import B2SharedTgw, B2SharedTgwAttachment, B2Vpn


class VpnStack(cdk.Stack):
    """
    Management account: Client VPN + the shared Transit Gateway.
    Other accounts: attach their private subnets to the shared Transit Gateway.
    """

    def __init__(
        self,
        scope: Construct,
        id: str,
        *,
        create_vpn: bool,
        cidr_block: str,
        server_certificate_arn: str,
        sso_vpn_group_id: str,
        organization_arn: str,
        transit_gateway_id: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, id, **kwargs)

        vpc = ec2.Vpc(
            scope=self, id="Vpc",
            ip_addresses=ec2.IpAddresses.cidr(cidr_block),
            # Set explicitly: without it CDK looks up AZs with AWS calls at synth time
            availability_zones=[f"{c.REGION}a", f"{c.REGION}b"],
            nat_gateways=1,
            subnet_configuration=[
                ec2.SubnetConfiguration(name="PublicSubnet", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=21),
                ec2.SubnetConfiguration(name="PrivateSubnet", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=19),
                ec2.SubnetConfiguration(name="IsolatedSubnet", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED, cidr_mask=22),
                ec2.SubnetConfiguration(name="VpnSubnet", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=27),
            ],
        )

        if create_vpn:
            B2Vpn(
                scope=self, id="Vpn", vpc=vpc, cidr_block=cidr_block,
                server_certificate_arn=server_certificate_arn, sso_vpn_group_id=sso_vpn_group_id,
            )
            shared_tgw = B2SharedTgw(scope=self, id="SharedTgw", organization_arn=organization_arn)
            B2SharedTgwAttachment(
                scope=self, id="VpnSubnetTgwAttachment", vpc=vpc,
                subnets=vpc.select_subnets(subnet_group_name="VpnSubnet").subnets,
                transit_gateway_id=shared_tgw.transit_gateway.ref,
            )
        else:
            B2SharedTgwAttachment(
                scope=self, id="PrivateSubnetTgwAttachment", vpc=vpc,
                subnets=vpc.select_subnets(subnet_group_name="PrivateSubnet").subnets,
                transit_gateway_id=transit_gateway_id,
            )

        cdk.Tags.of(self).add(key="owner", value="Platform")
        cdk.Tags.of(self).add(key="repo", value="ch-vpn")
