from constructs import Construct
from aws_cdk import aws_ec2 as ec2

from infra.constants import PLATFORM_AZS, PLATFORM_VPC_ID, DomainName
from infra.constructs.b1.dns import B1PrivateHostedZone, B1PublicHostedZone


class B2PublicHostedZones(Construct):
    """Public hosted zones: only instantiated in production"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        self.example = B1PublicHostedZone(
            scope=self,
            id="Example",
            domain_name=DomainName.EXAMPLE,
        )


class B2PrivateHostedZones(Construct):
    """Private hosted zone named <stage>.<domain>, attached to the stage VPC"""

    def __init__(self, scope: Construct, id: str, stage: str) -> None:
        super().__init__(scope, id)

        vpc = ec2.Vpc.from_vpc_attributes(
            scope=self,
            id="Vpc",
            vpc_id=PLATFORM_VPC_ID,
            availability_zones=PLATFORM_AZS,
        )

        self.example = B1PrivateHostedZone(
            scope=self,
            id="Example",
            domain_name=DomainName.EXAMPLE,
            stage=stage,
            vpc=vpc,
        )
