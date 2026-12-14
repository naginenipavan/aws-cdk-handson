<a id="top"></a>

# 🔌 05 - Custom Resources

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 5, book pages 49–59. Code repo: <https://github.com/Real-Life-IaC/ch-cdk-custom-resources>
> **Contents in the book:** 5.1 How custom resources work · 5.2 AWS custom resources (Batch + Container Insights) · 5.3 External custom resources (Databricks storage configuration)
> **Status:** chapter read in full. Practice in [`practice/05-custom-resources`](practice/05-custom-resources): **8 tests pass** (5 handler unit tests with mocks, 3 synth checks), and both stacks **synthesize with the CDK CLI**. **Not run:** any deploy, the Batch compute environment, and the Databricks call (no AWS or Databricks account used).

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [How a custom resource works](#s1) | Lesson |
| 2 | [AWS custom resource: SDK call](#s2) | Lesson |
| 3 | [External custom resource: provider Lambda](#s3) | Lesson |
| 4 | [Example A: Container Insights on a Batch environment](#s4) | Example |
| 5 | [Example B: Databricks storage configuration](#s5) | Example |
| 6 | [Error path: the handler's unsupported resource](#s6) | Example |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. How a custom resource works

> **Custom resource** = a resource Cfn does not know how to create. Cfn sends an event to a **provider** (a Lambda), waits for its answer, and keeps the result in the stack.

| Stack event | Lambda gets | Lambda must return |
|-------------|-------------|--------------------|
| Create | `RequestType: Create` + your properties | a `PhysicalResourceId` |
| Update | `RequestType: Update` + old `PhysicalResourceId` | the same or a new id |
| Delete | `RequestType: Delete` + the id to remove | the id |

Cfn does this on the stack's own lifecycle, so you do not call the API from your laptop.

> 📝 **Note:** CDK builds the provider Lambda for you. With `AwsCustomResource` you do not write a handler at all. You write one only for an external API.

**When to use one:** the resource is missing from Cfn, or you must call an external API. If Cfn supports it, use Cfn.

<br>

---

<br>

<a id="s2"></a>
## 2. AWS custom resource: SDK call

`cr.AwsCustomResource` calls any AWS SDK method during create, update or delete.

```python
cr.AwsCustomResource(
    scope=self, id="ContainerInsights",
    policy=cr.AwsCustomResourcePolicy.from_sdk_calls(
        resources=cr.AwsCustomResourcePolicy.ANY_RESOURCE),
    on_update=cr.AwsSdkCall(
        service="@aws-sdk/client-ecs",
        action="UpdateClusterCommand",
        parameters={...},
        physical_resource_id=cr.PhysicalResourceId.of("compute-resource-insights"),
    ),
)
```

| Piece | Meaning |
|-------|---------|
| `on_create` / `on_update` / `on_delete` | which SDK call runs for each event. If you set only `on_update`, it also runs on create |
| `physical_resource_id` | the id Cfn stores. `from_response("path")` takes it from the SDK answer |
| `get_response_field_reference("path")` | pass an SDK answer to the next custom resource |
| `policy` | the IAM permissions the provider gets. `ANY_RESOURCE` is broad, so narrow it when you can |

Service and action names can be SDK v3 style (`@aws-sdk/client-batch` + `DescribeComputeEnvironmentsCommand`) or the short forms (`batch` + `DescribeComputeEnvironments`). Both are accepted (checked in the CDK docs).

<br>

---

<br>

<a id="s3"></a>
## 3. External custom resource: provider Lambda

For a third-party API you write the handler:

```python
def lambda_handler(event, context):
    request_type = event["RequestType"]          # Create | Update | Delete
    if request_type == "Create":
        storage = client.create(...)
        return {"PhysicalResourceId": storage.id}
    ...
```

Then wire it in CDK:

| Step | CDK piece |
|------|-----------|
| Lambda that runs the handler | `_lambda.DockerImageFunction` (or a folder asset) |
| Let the Lambda read the secret | `secret.grant_read(function)` |
| Provider that connects the Lambda to Cfn | `cr.Provider(on_event_handler=function)` |
| The resource itself | `cdk.CustomResource(service_token=provider.service_token, properties={...})` |

> ⚠️ **Warning:** a Lambda has a **15-minute** timeout. If the external resource takes longer, you need an **asynchronous** provider that polls until the work is done. The book mentions this and does not build it.

> ⚠️ **Warning:** the secret must exist before the stack runs. CDK only refers to it by name.

<br>

---

<br>

<a id="s4"></a>
## 4. Example A: Container Insights on a Batch environment

**Why:** CloudFormation cannot turn on Container Insights for a Batch compute environment. The book uses two `AwsCustomResource` calls:

1. `DescribeComputeEnvironments` → read the ECS cluster ARN of the Batch environment.
2. `UpdateCluster` on that ARN → set `containerInsights=enabled`.

**What I built** ([`practice/05-custom-resources`](practice/05-custom-resources), `src/stack_aws_custom_resource.py`). Three changes from the book, all because the book's code does not run offline or in this CDK version:

| Book | Practice | Why |
|------|----------|-----|
| `ssm.StringParameter.value_from_lookup` for the VPC | a small `ec2.Vpc` in the stack | a lookup needs an AWS account at synth time |
| `batch.FargateComputeEnvironment` (alpha, `aws_batch_alpha`) | the L1 `CfnComputeEnvironment` with `FARGATE` | the alpha module is **not** in aws-cdk-lib 2.279 |
| `maxVcpus` property name | `maxv_cpus` | the L1 property name in this version |

**Synth result** (`cdk synth BatchStack`):

```
AWS::Batch::ComputeEnvironment   1
Custom::AWS                      2    ← BatchEcsCluster, ContainerInsights
AWS::IAM::Policy                 2
AWS::Lambda::Function            1    ← the framework Lambda that runs the SDK calls
AWS::EC2::VPC / Subnet / …       (the VPC I created)
```

The SDK call bodies are JSON strings inside the template. `DescribeComputeEnvironmentsCommand`, `UpdateClusterCommand` and `containerInsights` all appear.

> 📝 **Note:** `Custom::AWS` is the type CDK gives every `AwsCustomResource`. In my synth output these custom resources have `UpdateReplacePolicy: Delete`.

**Not run:** deploying the Batch environment. I could not test the L1 compute environment in AWS, so whether it deploys unchanged is **unverified**.

<br>

---

<br>

<a id="s5"></a>
## 5. Example B: Databricks storage configuration

**Why:** the Databricks API creates a **storage configuration**, which points at an S3 bucket. The stack needs that id before it can build a workspace.

**Parts** (`src/stack_external_custom_resource.py`, `assets/databricks_provider_lambda/`):

| Part | What it does |
|------|-------------|
| `s3.Bucket` | the bucket Databricks will use (destroyed with the stack) |
| `Secret.from_secret_name_v2("/databricks/service-principal/cdk")` | the service principal's credentials, created by hand in Secrets Manager |
| `DockerImageFunction` | runs `handler.py`, built from a `Dockerfile` (Lambda base image + `databricks-sdk`) |
| `cr.Provider` + `cdk.CustomResource` | connects the Lambda to Cfn and passes `DatabricksBucketName` |

**The handler** (`handler.py`) does three things by `RequestType`:

| Request | Databricks call | Returns |
|---------|----------------|---------|
| Create | `account_client.storage.create(storage_configuration_name, root_bucket_info)` | the new `storage_configuration_id` |
| Update | nothing: Databricks cannot update a storage configuration | the same id |
| Delete | `account_client.storage.delete(storage_configuration_id)` | the id |

I checked the Databricks SDK signatures against the installed `databricks-sdk`: `storage.create(storage_configuration_name, root_bucket_info, *, role_arn=None)` and `storage.delete(storage_configuration_id)`. The handler matches them.

**Unit tests** (`tests/test_databricks_handler.py`): Secrets Manager and `AccountClient` are mocked, so no call leaves the machine.

| Test | Checks |
|------|--------|
| `test_create_returns_new_storage_configuration_id` | create returns `sc-123` and passes the name and bucket |
| `test_update_keeps_physical_id_and_does_not_recreate` | update does not call `create` |
| `test_delete_removes_storage_configuration` | delete calls `storage.delete` with the right id |
| `test_secret_is_read_from_the_expected_name` | secret id is `/databricks/service-principal/cdk` |
| `test_unsupported_resource_raises` | any other resource raises `ValueError` |

**Synth result** (`cdk synth DatabricksStack`): one `AWS::CloudFormation::CustomResource`, two `AWS::Lambda::Function` (**our** image Lambda plus the provider's framework Lambda), one S3 bucket.

> 📝 **Note:** the custom resource appears as `AWS::CloudFormation::CustomResource` here (from `cdk.CustomResource`), but `Custom::AWS` in example A (from `AwsCustomResource`). Both are Cfn custom resources.

**Not run:** the Docker build and push, the deploy, and any call to Databricks. I did not have a Databricks account.

<br>

---

<br>

<a id="s6"></a>
## 6. Error path: the handler's unsupported resource

The handler raises for anything except `StorageConfiguration`:

```python
bad["ResourceProperties"]["DatabricksResource"] = "Workspace"
handler.lambda_handler(bad, None)   # ValueError: Unsupported Databricks resource
```

The test `test_unsupported_resource_raises` checks this. In Cfn, the stack would then fail with that message, and roll back. That is the right place for the error: the stack shows the reason in the events.

> 💡 **Tip:** keep handler errors **specific** (`Unsupported Databricks resource`), so the Cfn event log tells you what went wrong without reading the Lambda logs first.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
WHEN
Cfn supports it            -> use Cfn
Cfn lacks a property       -> AwsCustomResource (SDK call)
external API               -> Provider + handler Lambda

AWS SDK CALL (AwsCustomResource)
on_create / on_update / on_delete = AwsSdkCall(service, action, parameters)
physical_resource_id = PhysicalResourceId.from_response("path") | .of("id")
get_response_field_reference("path")   pass an answer to the next resource
policy = from_sdk_calls(resources=ANY_RESOURCE)   narrow it when you can

PROVIDER (external API)
RequestType: Create | Update | Delete
return {"PhysicalResourceId": id}
cr.Provider(on_event_handler=fn)  ->  CustomResource(service_token=provider.service_token)

GOTCHAS
Lambda timeout 15 min: long jobs need an async provider
secret must exist before deploy
Custom::AWS vs AWS::CloudFormation::CustomResource (both are custom resources)
test handlers with mocks; no account needed
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
