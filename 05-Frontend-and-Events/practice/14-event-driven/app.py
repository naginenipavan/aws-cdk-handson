import aws_cdk as cdk

from infra import constants as c
from infra.stack import PubSubStack

app = cdk.App()
PubSubStack(app, "PubSub-sandbox", env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION))
app.synth()
