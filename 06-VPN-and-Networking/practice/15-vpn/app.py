import aws_cdk as cdk

from infra import constants as c
from infra.stack import VpnStack

app = cdk.App()

VpnStack(
    app, "Vpn-management", create_vpn=True, cidr_block="10.144.0.0/16",
    server_certificate_arn=c.SERVER_CERTIFICATE_ARN, sso_vpn_group_id=c.SSO_VPN_GROUP_ID,
    organization_arn=c.ORGANIZATION_ARN, transit_gateway_id=c.DUMMY_TGW_ID,
    env=cdk.Environment(account=c.MANAGEMENT_ACCOUNT, region=c.REGION),
)

# Before the TGW exists, other accounts keep the dummy value (no attachment yet)
VpnStack(
    app, "Vpn-staging", create_vpn=False, cidr_block="10.80.0.0/16",
    server_certificate_arn=c.SERVER_CERTIFICATE_ARN, sso_vpn_group_id=c.SSO_VPN_GROUP_ID,
    organization_arn=c.ORGANIZATION_ARN, transit_gateway_id=c.DUMMY_TGW_ID,
    env=cdk.Environment(account=c.STAGING_ACCOUNT, region=c.REGION),
)

app.synth()
