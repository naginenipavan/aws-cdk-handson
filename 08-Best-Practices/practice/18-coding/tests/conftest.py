import json
import os
from typing import Any

import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Template

from infra import constants as c
from infra.stack import CodingStack


@pytest.fixture(scope="session", name="context")
def context_fixture() -> dict[str, Any]:
    """Book 18.5.2: merge cdk.context.json with the context in cdk.json."""
    with open(os.path.join(os.getcwd(), "cdk.context.json"), "r") as file:
        cdk_context = json.loads(file.read())
    with open(os.path.join(os.getcwd(), "cdk.json"), "r") as file:
        cdk_config = json.loads(file.read())
    return {**cdk_context, **cdk_config["context"]}


@pytest.fixture(scope="session", name="template")
def template_fixture(context) -> Template:
    app = cdk.App(context=context)
    stack = CodingStack(app, "TestStack",
                        env=cdk.Environment(account=c.ACCOUNT, region=c.REGION))
    return Template.from_stack(stack)
