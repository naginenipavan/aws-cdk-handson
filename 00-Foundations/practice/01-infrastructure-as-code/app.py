#!/usr/bin/env python3
import aws_cdk as cdk

from src.cdk_stack import MyStack
from src.cdk_complex_stack import MyComplexStack

app = cdk.App()
MyStack(app, "BasicStack")
MyComplexStack(app, "ComplexStack")
app.synth()
