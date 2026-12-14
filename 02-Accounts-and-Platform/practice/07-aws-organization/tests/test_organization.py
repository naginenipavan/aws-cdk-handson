import aws_cdk as cdk
import pytest

from aws_cdk.assertions import Template

from infra.stack import OrgsStack


@pytest.fixture(scope="module")
def template() -> Template:
    app = cdk.App()
    return Template.from_stack(OrgsStack(app, "Orgs"))


def test_one_organization_with_all_features(template: Template):
    template.resource_count_is("AWS::Organizations::Organization", 1)
    template.has_resource_properties(
        "AWS::Organizations::Organization", {"FeatureSet": "ALL"}
    )


def test_two_organizational_units(template: Template):
    units = template.find_resources("AWS::Organizations::OrganizationalUnit")
    names = sorted(u["Properties"]["Name"] for u in units.values())

    assert names == ["HigherEnv", "LowerEnv"]


def test_three_accounts_with_expected_names(template: Template):
    accounts = template.find_resources("AWS::Organizations::Account")
    names = sorted(a["Properties"]["AccountName"] for a in accounts.values())

    assert names == ["Production", "Sandbox", "Staging"]


def test_every_account_is_placed_under_an_ou(template: Template):
    accounts = template.find_resources("AWS::Organizations::Account")

    for account in accounts.values():
        assert len(account["Properties"]["ParentIds"]) == 1


def test_duplicate_account_name_is_rejected():
    """Same name twice gives the same construct id: CDK refuses it at synth."""
    from infra.constructs.l2.orgs import L2Organization, FeatureSet

    app = cdk.App()
    stack = cdk.Stack(app, "Dup")
    org = L2Organization(scope=stack, id="Organization", feature_set=FeatureSet.ALL)
    org.add_account(name="Sandbox", email="a@example.com")

    with pytest.raises(RuntimeError, match="already a Construct with name .Sandbox."):
        org.add_account(name="Sandbox", email="b@example.com")
