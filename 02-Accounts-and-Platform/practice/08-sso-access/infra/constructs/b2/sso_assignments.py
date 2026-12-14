from aws_cdk import aws_iam as iam
from constructs import Construct

from infra import constants
from infra.constructs.b1.sso import (
    B1AdministratorAccess,
    B1BillingAccess,
    B1PowerUserAccess,
    B1ReadOnlyAccess,
)
from infra.constructs.l2.sso import AccountTarget, GroupPrincipal, SsoInstance

sso_instance = SsoInstance(constants.SSO_INSTANCE_ARN)

engineers_group = GroupPrincipal(constants.ENGINEERS_GROUP_ID)
administrators_group = GroupPrincipal(constants.ADMINISTRATORS_GROUP_ID)
finance_group = GroupPrincipal(constants.FINANCE_GROUP_ID)


class B2SsoAssignments(Construct):
    """Permission sets and assignments for our groups"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        production_target = AccountTarget(constants.PRODUCTION_ACCOUNT_ID)
        staging_target = AccountTarget(constants.STAGING_ACCOUNT_ID)
        sandbox_target = AccountTarget(constants.SANDBOX_ACCOUNT_ID)
        management_target = AccountTarget(constants.MANAGEMENT_ACCOUNT_ID)

        # Read-only everywhere except management; plus Lambda invoke as an inline policy
        read_only = B1ReadOnlyAccess(
            scope=self,
            id="ReadOnly",
            sso_instance=sso_instance,
            inline_policy=iam.PolicyDocument(
                statements=[
                    iam.PolicyStatement(
                        effect=iam.Effect.ALLOW,
                        actions=["lambda:InvokeFunction"],
                        resources=["*"],
                    )
                ]
            ),
        )
        read_only.create_assignment(
            principal=engineers_group,
            targets=[production_target, staging_target, sandbox_target],
        )

        # Power user only in sandbox
        power_user = B1PowerUserAccess(scope=self, id="PowerUser", sso_instance=sso_instance)
        power_user.create_assignment(principal=engineers_group, targets=[sandbox_target])

        # Administrators everywhere, including management
        administrator = B1AdministratorAccess(scope=self, id="Administrator", sso_instance=sso_instance)
        administrator.create_assignment(
            principal=administrators_group,
            targets=[production_target, staging_target, sandbox_target, management_target],
        )

        # Finance: billing console in the management account only
        billing = B1BillingAccess(scope=self, id="Billing", sso_instance=sso_instance)
        billing.create_assignment(principal=finance_group, targets=[management_target])
