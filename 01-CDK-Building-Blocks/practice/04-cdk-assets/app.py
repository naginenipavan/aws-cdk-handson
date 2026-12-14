#!/usr/bin/env python3
import aws_cdk as cdk

from src.stack import MyStack
from src.stack_docker_lambda import StackDockerLambda
from src.stack_s3_lambda import StackS3Lambda

app = cdk.App()
MyStack(app, "AssetsStack")
StackS3Lambda(app, "S3LambdaStack")
StackDockerLambda(app, "DockerLambdaStack")
app.synth()
