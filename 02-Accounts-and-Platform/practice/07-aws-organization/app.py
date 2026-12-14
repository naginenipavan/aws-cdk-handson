#!/usr/bin/env python3
import aws_cdk as cdk

from infra.stack import OrgsStack

app = cdk.App()
OrgsStack(app, "Orgs")
app.synth()
