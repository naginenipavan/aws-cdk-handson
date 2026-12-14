from constructs import Construct
from aws_cdk import Aws
from aws_cdk import aws_iam as iam

from infra.constants import GITHUB_ORG, AwsStage


class B2GithubOidc(Construct):
    """Set up GitHub OpenID Connect (OIDC): no access keys needed in workflows"""

    def __init__(self, scope: Construct, id: str, stage: AwsStage) -> None:
        super().__init__(scope, id)

        oidc_provider = iam.OpenIdConnectProvider(
            scope=self,
            id="Provider",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
            thumbprints=[
                "6938fd4d98bab03faadb97b34396831e3780aea1",
                "1c58a3a8518e8759bf075b76b750d4f2df264fcd",
            ],
        )

        # Only allow connections from our org, and only through GitHub environments
        permissions = [f"repo:{GITHUB_ORG}/*:environment:{stage}"]
        # Sandbox: any branch/environment may deploy
        if stage == AwsStage.SANDBOX:
            permissions.append(f"repo:{GITHUB_ORG}/*:*")

        self.deployer_role = iam.Role(
            scope=self,
            id="DeployerRole",
            assumed_by=iam.WebIdentityPrincipal(
                identity_provider=oidc_provider.open_id_connect_provider_arn,
                conditions={
                    "ForAnyValue:StringLike": {
                        "token.actions.githubusercontent.com:sub": permissions,
                    },
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                    },
                },
            ),
            inline_policies={
                "AllowAssumeRole": iam.PolicyDocument(
                    statements=[
                        iam.PolicyStatement(
                            effect=iam.Effect.ALLOW,
                            actions=["sts:AssumeRole"],
                            resources=[
                                f"arn:aws:iam::{Aws.ACCOUNT_ID}:role/cdk-*-{Aws.ACCOUNT_ID}-*"
                            ],
                        )
                    ]
                )
            },
        )
