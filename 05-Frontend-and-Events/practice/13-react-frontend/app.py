import aws_cdk as cdk

from infra import constants as c
from infra.stack import StaticSiteStack

app = cdk.App()

# Production gets the WAF; sandbox does not (book: save WAF cost in lower environments)
StaticSiteStack(
    app,
    "StaticSite-production",
    web_acl_arn=c.WAF_WEB_ACL_ARN,
    asset_path="site/out",
    env=cdk.Environment(account=c.PRODUCTION_ACCOUNT, region=c.REGION),
)

StaticSiteStack(
    app,
    "StaticSite-sandbox",
    web_acl_arn=None,
    asset_path="site/out",
    env=cdk.Environment(account=c.SANDBOX_ACCOUNT, region=c.REGION),
)

app.synth()
