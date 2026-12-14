import aws_cdk as cdk

from infra import constants as c
from infra.colocated.stack import ColocatedStack
from infra.config import MicroserviceConfig
from infra.config_stack import ConfiguredStack
from infra.sharing.stack import ConsumerStack, ProducerStack

app = cdk.App()

# Shared resource through SSM: producer and consumer in the same account
ProducerStack(app, "Sharing-producer-sandbox",
              env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION))
ConsumerStack(app, "Sharing-consumer-sandbox",
              env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION))

# Same stack definition, one instance per account (book code 17.10)
for name, account, config in [
    ("Colocated-sandbox", c.SANDBOX_ACCOUNT, MicroserviceConfig()),
    ("Colocated-staging", c.STAGING_ACCOUNT, MicroserviceConfig(lambda_memory=512)),
]:
    ColocatedStack(app, name, env=cdk.Environment(account=account, region=c.REGION))
    ConfiguredStack(app, f"Configured-{name}", config=config,
                    env=cdk.Environment(account=account, region=c.REGION))

app.synth()
