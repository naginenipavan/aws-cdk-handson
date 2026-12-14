import aws_cdk as cdk

from constructs import Construct

from infra.constructs.b2.organization import B2Organization


class OrgsStack(cdk.Stack):
    """Create the AWS Organization with its OUs and accounts"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        self.organization = B2Organization(scope=self, id="Organization")
