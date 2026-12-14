import aws_cdk as cdk

from constructs import Construct

from infra.constructs.b2.sso_assignments import B2SsoAssignments


class SsoStack(cdk.Stack):
    """Create the Identity Center permission sets and assignments"""

    def __init__(self, scope: Construct, id: str, **kwargs) -> None:
        super().__init__(scope, id, **kwargs)

        B2SsoAssignments(scope=self, id="SsoAssignments")

        cdk.Tags.of(self).add(key="owner", value="Platform")
        cdk.Tags.of(self).add(key="repo", value="ch-orgs-sso")
        cdk.Tags.of(self).add(key="stack", value=self.stack_name)
