#!/usr/bin/env python3
import aws_cdk as cdk

from infra import constants
from infra.stack import SsoStack

app = cdk.App()
SsoStack(
    app,
    "SsoManagement",
    env=cdk.Environment(account=constants.MANAGEMENT_ACCOUNT_ID, region="us-east-1"),
)
app.synth()
