import aws_cdk as cdk

from infra import constants as c
from infra.stack import CodingStack

app = cdk.App()
CodingStack(app, "Coding-sandbox", env=cdk.Environment(account=c.ACCOUNT, region=c.REGION))
app.synth()
