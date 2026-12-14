#!/usr/bin/env python3
import aws_cdk as cdk

from src.stack_aws_custom_resource import BatchStack
from src.stack_external_custom_resource import DatabricksStack

app = cdk.App()
BatchStack(app, "BatchStack")
DatabricksStack(app, "DatabricksStack")
app.synth()
