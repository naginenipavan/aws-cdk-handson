import aws_cdk as cdk
from constructs import Construct

from infra.constructs.b2.firewall import B2CloudfrontFirewall


class FirewallStack(cdk.Stack):
    """Stack for firewall resources"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        B2CloudfrontFirewall(scope=self, id="CloudFrontFirewall")
