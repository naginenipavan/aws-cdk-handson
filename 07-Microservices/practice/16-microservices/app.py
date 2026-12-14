import aws_cdk as cdk

from infra import constants as c
from infra.stack import MicroservicesStack

app = cdk.App()
MicroservicesStack(
    app, "Microservices-sandbox",
    env=cdk.Environment(account=c.ACCOUNT, region=c.REGION),
)
app.synth()
