from constructs import Construct
from aws_cdk import aws_certificatemanager as acm
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_route53 as route53
from aws_cdk import aws_ssm as ssm


class B1PublicHostedZone(Construct):
    """Route 53 public hosted zone plus a certificate validated by DNS"""

    def __init__(self, scope: Construct, id: str, domain_name: str) -> None:
        super().__init__(scope, id)

        zone_name = domain_name
        self.hosted_zone = route53.PublicHostedZone(
            scope=self,
            id="HostedZone",
            zone_name=zone_name,
            caa_amazon=False,
            comment=f"{zone_name} Public Hosted Zone",
        )

        # Validation records are added to the public zone automatically
        self.certificate = acm.Certificate(
            scope=self,
            id="Certificate",
            domain_name=zone_name,
            subject_alternative_names=[f"*.{zone_name}"],
            validation=acm.CertificateValidation.from_dns(hosted_zone=self.hosted_zone),
        )

        ssm.StringParameter(
            scope=self, id="ZoneName", string_value=zone_name,
            parameter_name=f"/platform/dns/{zone_name}/name",
        )


class B1PrivateHostedZone(Construct):
    """Route 53 private hosted zone for one stage, plus a certificate validated by email"""

    def __init__(
        self,
        scope: Construct,
        id: str,
        domain_name: str,
        stage: str,
        vpc: ec2.IVpc,
    ) -> None:
        super().__init__(scope, id)

        # The book reads the stage from SSM here; this practice passes it in (see README)
        zone_name = f"{stage}.{domain_name}"
        self.hosted_zone = route53.HostedZone(
            scope=self,
            id="HostedZone",
            vpcs=[vpc],
            zone_name=zone_name,
            comment=f"{zone_name} Private Hosted Zone",
        )

        # Private zones are not visible to ACM's DNS checks, so use email validation
        self.certificate = acm.Certificate(
            scope=self,
            id="Certificate",
            domain_name=zone_name,
            subject_alternative_names=[f"*.{zone_name}"],
            validation=acm.CertificateValidation.from_email(),
        )
