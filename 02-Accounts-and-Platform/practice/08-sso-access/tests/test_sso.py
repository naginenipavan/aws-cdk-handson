import json

import aws_cdk as cdk
import pytest

from aws_cdk.assertions import Template

from infra import constants
from infra.stack import SsoStack


@pytest.fixture(scope="module")
def template() -> Template:
    app = cdk.App()
    return Template.from_stack(SsoStack(app, "Sso"))


def test_four_permission_sets(template: Template):
    template.resource_count_is("AWS::SSO::PermissionSet", 4)


def test_nine_assignments(template: Template):
    # ReadOnly x3 + PowerUser x1 + Administrator x4 + Billing x1
    template.resource_count_is("AWS::SSO::Assignment", 9)


def test_only_administrators_and_billing_touch_management(template: Template):
    assignments = template.find_resources("AWS::SSO::Assignment")
    management = [
        a for a in assignments.values()
        if a["Properties"]["TargetId"] == constants.MANAGEMENT_ACCOUNT_ID
    ]
    assert len(management) == 2


def test_power_user_is_only_in_sandbox(template: Template):
    assignments = template.find_resources("AWS::SSO::Assignment")
    power_user_targets = [
        a["Properties"]["TargetId"]
        for a in assignments.values()
        if a["Properties"]["PrincipalId"] == constants.ENGINEERS_GROUP_ID
        and "PowerUser" in json.dumps(a["Properties"]["PermissionSetArn"])
    ]
    assert power_user_targets == [constants.SANDBOX_ACCOUNT_ID]


def test_read_only_has_the_lambda_inline_policy(template: Template):
    permission_sets = template.find_resources("AWS::SSO::PermissionSet")
    read_only = [p for p in permission_sets.values() if p["Properties"]["Name"] == "ReadOnly"]

    assert len(read_only) == 1
    assert "lambda:InvokeFunction" in json.dumps(read_only[0]["Properties"]["InlinePolicy"])
