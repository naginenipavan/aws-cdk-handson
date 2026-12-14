import aws_cdk as cdk

from infra.stack import FirewallStack

app = cdk.App()

# CLOUDFRONT-scope WAF resources must be created in us-east-1
FirewallStack(
    scope=app,
    id="Firewall-production",
    env=cdk.Environment(account="333333333333", region="us-east-1"),
)

app.synth()
