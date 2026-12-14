import aws_cdk as cdk

from infra.constants import ACCOUNT_IDS, AwsStage
from infra.stack import PlatformStack

app = cdk.App()

# Use fixed envs so synth works offline (AZ lookups use the committed cdk.context.json)
REGION = "us-east-1"

PlatformStack(
    scope=app,
    id=f"Platform-{AwsStage.STAGING}",
    env=cdk.Environment(account=ACCOUNT_IDS[AwsStage.STAGING], region=REGION),
    stage=AwsStage.STAGING,
    cidr_block="10.80.0.0/16",
    max_azs=2,
    nat_gateways=0,  # book: #NATs = 1 in real life
)

PlatformStack(
    scope=app,
    id=f"Platform-{AwsStage.PRODUCTION}",
    env=cdk.Environment(account=ACCOUNT_IDS[AwsStage.PRODUCTION], region=REGION),
    stage=AwsStage.PRODUCTION,
    cidr_block="10.16.0.0/16",
    max_azs=3,
    nat_gateways=1,  # book: #NATs = #AZs in real life
)

app.synth()
