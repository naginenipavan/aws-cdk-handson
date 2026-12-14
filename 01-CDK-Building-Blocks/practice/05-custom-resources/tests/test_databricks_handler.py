import json
from unittest.mock import MagicMock, patch

import pytest

import handler  # assets/databricks_provider_lambda/handler.py (on sys.path via pytest.ini)


SECRET = json.dumps(
    {"account_id": "acct-1", "client_id": "cid", "client_secret": "csecret"}
)


def event(request_type, physical_id=None):
    evt = {
        "RequestType": request_type,
        "ResourceProperties": {
            "DatabricksResource": "StorageConfiguration",
            "DatabricksResourceName": "DatabricksStorageConfiguration",
            "DatabricksBucketName": "my-bucket",
        },
    }
    if physical_id:
        evt["PhysicalResourceId"] = physical_id
    return evt


@pytest.fixture
def fake_client():
    """Replace the Secrets Manager client and the Databricks AccountClient."""
    secrets = MagicMock()
    secrets.get_secret_value.return_value = {"SecretString": SECRET}
    account = MagicMock()
    account.storage.create.return_value = MagicMock(storage_configuration_id="sc-123")

    with patch.object(handler, "secrets_manager_client", secrets), patch.object(
        handler, "AccountClient", return_value=account
    ) as account_cls:
        yield {"secrets": secrets, "account": account, "account_cls": account_cls}


def test_create_returns_new_storage_configuration_id(fake_client):
    result = handler.lambda_handler(event("Create"), None)

    assert result == {"PhysicalResourceId": "sc-123"}
    fake_client["account"].storage.create.assert_called_once()
    kwargs = fake_client["account"].storage.create.call_args.kwargs
    assert kwargs["storage_configuration_name"] == "DatabricksStorageConfiguration"
    assert kwargs["root_bucket_info"].bucket_name == "my-bucket"


def test_update_keeps_physical_id_and_does_not_recreate(fake_client):
    result = handler.lambda_handler(event("Update", "sc-old"), None)

    assert result == {"PhysicalResourceId": "sc-old"}
    fake_client["account"].storage.create.assert_not_called()


def test_delete_removes_storage_configuration(fake_client):
    result = handler.lambda_handler(event("Delete", "sc-old"), None)

    assert result == {"PhysicalResourceId": "sc-old"}
    fake_client["account"].storage.delete.assert_called_once_with(
        storage_configuration_id="sc-old"
    )


def test_secret_is_read_from_the_expected_name(fake_client):
    handler.lambda_handler(event("Create"), None)

    fake_client["secrets"].get_secret_value.assert_called_with(
        SecretId="/databricks/service-principal/cdk"
    )


def test_unsupported_resource_raises(fake_client):
    bad = event("Create")
    bad["ResourceProperties"]["DatabricksResource"] = "Workspace"

    with pytest.raises(ValueError, match="Unsupported Databricks resource"):
        handler.lambda_handler(bad, None)
