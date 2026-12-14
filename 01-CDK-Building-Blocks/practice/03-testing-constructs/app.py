#!/usr/bin/env python3
import aws_cdk as cdk

from src.stack import MyStack

app = cdk.App()
MyStack(app, "TestStack")
app.synth()
