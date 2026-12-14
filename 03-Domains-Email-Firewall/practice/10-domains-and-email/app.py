import aws_cdk as cdk

from infra.constants import ACCOUNT_IDS, REGION
from infra.stack import DomainEmailStack

app = cdk.App()

# No management stack: it has no private hosted zone (book, section 10.1)
for stage in ("sandbox", "staging", "production"):
    DomainEmailStack(
        scope=app,
        id=f"DomainEmailStack-{stage}",
        stage=stage,
        public_hosted_zone=(stage == "production"),  # public zone only in production
        env=cdk.Environment(account=ACCOUNT_IDS[stage], region=REGION),
    )

app.synth()
