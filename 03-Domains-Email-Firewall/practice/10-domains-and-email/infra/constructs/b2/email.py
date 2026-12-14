from constructs import Construct

from infra.constructs.b1.ses import B1EmailService
from infra.constructs.b2.dns import B2PublicHostedZones


class B2EmailServices(Construct):
    """Email service for each domain"""

    def __init__(self, scope: Construct, id: str, hosted_zones: B2PublicHostedZones) -> None:
        super().__init__(scope, id)

        B1EmailService(
            scope=self,
            id="ExampleEmailService",
            domain_name=hosted_zones.example.hosted_zone.zone_name,
            mail_from_subdomain="mail",
            public_hosted_zone=hosted_zones.example.hosted_zone,
            email_usernames=["support"],
            smtp_usernames=["auth0"],
        )
