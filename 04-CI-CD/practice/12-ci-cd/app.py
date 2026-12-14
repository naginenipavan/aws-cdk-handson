import aws_cdk as cdk

from src.stack import BucketStack

app = cdk.App()

# Stack names match the deploy workflow: cdk deploy CiCd-<stage>
for stage in ("sandbox", "staging", "production"):
    BucketStack(app, f"CiCd-{stage}")

app.synth()
