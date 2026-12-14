#!/usr/bin/env python3
import aws_cdk as cdk

from stack import MyStack

app = cdk.App()
MyStack(
    app,
    "SharingConstructs",
    env=cdk.Environment(account="111111111111", region="us-east-1"),
)
app.synth()
