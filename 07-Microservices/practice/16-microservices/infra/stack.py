import aws_cdk as cdk
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_events as events
from aws_cdk import aws_kms as kms
from aws_cdk import aws_route53 as route53
from constructs import Construct

from infra import constants as c
from infra.constructs.b1.api_gateway import B1ApiGateway
from infra.constructs.b1.aurora_db import B1AuroraDB
from infra.constructs.b2.download_service import B2DownloadService
from infra.constructs.b2.email_service import B2EmailService


class MicroservicesStack(cdk.Stack):
    """Imports the platform (VPC, DNS, KMS, event bus) by ID, then builds the two services"""

    def __init__(self, scope: Construct, id: str, *, service_name: str = "microservices", **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        vpc = ec2.Vpc.from_vpc_attributes(
            scope=self, id="Vpc",
            vpc_id=c.VPC_ID,
            availability_zones=c.AVAILABILITY_ZONES,
            private_subnet_ids=c.PRIVATE_SUBNET_IDS,
        )
        private_subnets = [
            ec2.Subnet.from_subnet_id(scope=self, id=f"PrivateSubnet{i}", subnet_id=sid)
            for i, sid in enumerate(c.PRIVATE_SUBNET_IDS)
        ]
        hosted_zone = route53.HostedZone.from_hosted_zone_attributes(
            scope=self, id="HostedZone", hosted_zone_id=c.HOSTED_ZONE_ID, zone_name=c.DOMAIN,
        )
        certificate = acm.Certificate.from_certificate_arn(scope=self, id="Certificate", certificate_arn=c.CERTIFICATE_ARN)
        kms_key = kms.Key.from_key_arn(scope=self, id="KmsKey", key_arn=c.KMS_KEY_ARN)
        event_bus = events.EventBus.from_event_bus_arn(scope=self, id="EventBus", event_bus_arn=c.EVENT_BUS_ARN)

        api_gateway = B1ApiGateway(
            scope=self, id="ApiGateway",
            vpc=vpc, private_subnets=private_subnets,
            hosted_zone=hosted_zone, certificate=certificate,
            subdomain_name=c.API_SUBDOMAIN, stage_name=c.STAGE,
        )
        aurora_db = B1AuroraDB(
            scope=self, id="AuroraDb",
            vpc=vpc, private_subnets=private_subnets, kms_key=kms_key,
            vpn_cidr_block=c.VPN_CIDR_BLOCK,
            service_name=service_name, database_name="microservices",
        )
        download = B2DownloadService(
            scope=self, id="DownloadService",
            vpc=vpc, event_bus=event_bus, api_gateway=api_gateway, aurora_db=aurora_db,
        )
        B2EmailService(
            scope=self, id="EmailService",
            vpc=vpc, event_bus=event_bus, aurora_db=aurora_db,
            cors_origins=api_gateway.cors_options.allow_origins,
        )

        cdk.Tags.of(self).add(key="owner", value="Platform")
        cdk.Tags.of(self).add(key="repo", value="ch-microservices")
