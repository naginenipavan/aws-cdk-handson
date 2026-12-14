from constructs import Construct

from infra.constructs.l2.orgs import FeatureSet, L2Organization


class B2Organization(Construct):
    """AWS Organizations resources"""

    def __init__(self, scope: Construct, id: str) -> None:
        super().__init__(scope, id)

        # Create the root of the organization
        self.organization = L2Organization(
            scope=self,
            id="Organization",
            feature_set=FeatureSet.ALL,
        )

        # Create organizational units
        higher_env_ou = self.organization.add_organizational_unit(name="HigherEnv")
        lower_env_ou = self.organization.add_organizational_unit(name="LowerEnv")

        # Create accounts. Emails are placeholders: use your own mailbox aliases.
        self.prod_account = higher_env_ou.add_account(
            name="Production",
            email="aws+production@example.com",
        )
        self.sandbox_account = lower_env_ou.add_account(
            name="Sandbox",
            email="aws+sandbox@example.com",
        )
        self.staging_account = lower_env_ou.add_account(
            name="Staging",
            email="aws+staging@example.com",
        )
