from constructs import Construct
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ssm as ssm


class B2Network(Construct):
    """Create a VPC and subnets following specific allocations"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        cidr_block: str,
        max_azs: int,
        nat_gateways: int,
    ) -> None:
        super().__init__(scope, id)

        self.vpc = ec2.Vpc(
            scope=self,
            id="Vpc",
            max_azs=max_azs,
            nat_gateways=nat_gateways,
            subnet_configuration=self.subnet_configuration,
            ip_addresses=ec2.IpAddresses.cidr(cidr_block=cidr_block),
            enable_dns_hostnames=True,
            enable_dns_support=True,
        )

        self.vpc.add_flow_log(id="FlowLog")

        ssm.StringParameter(
            scope=self,
            id="VpcId",
            string_value=self.vpc.vpc_id,
            description="VPC Id",
            parameter_name="/platform/vpc/id",
        )

    @property
    def subnet_configuration(self) -> list[ec2.SubnetConfiguration]:
        """Subnet netmasks from the book's allocation (Table 9.3)"""
        return [
            ec2.SubnetConfiguration(name="PublicSubnet", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=21),
            ec2.SubnetConfiguration(name="PrivateSubnet", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=19),
            ec2.SubnetConfiguration(name="IsolatedSubnet", subnet_type=ec2.SubnetType.PRIVATE_ISOLATED, cidr_mask=22),
            ec2.SubnetConfiguration(name="VpnSubnet", subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=27),
        ]
