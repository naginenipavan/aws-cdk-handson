# Practice 05 - Custom resources

Companion to [`01-CDK-Building-Blocks/05-custom-resources.md`](../../05-custom-resources.md).

| Path | What it is |
|------|-----------|
| `app.py` | two stacks: `BatchStack`, `DatabricksStack` |
| `src/stack_aws_custom_resource.py` | Batch compute environment + two `AwsCustomResource` calls (Container Insights) |
| `src/stack_external_custom_resource.py` | S3 bucket, secret lookup, image Lambda, `cr.Provider`, `CustomResource` |
| `assets/databricks_provider_lambda/` | `handler.py`, `Dockerfile`, `requirements.txt` for the provider |
| `tests/test_databricks_handler.py` | handler unit tests with mocks (no AWS, no Databricks) |
| `tests/test_stacks_synth.py` | synth checks for both stacks |

**Run:**

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                 # expect 8 passed
cdk ls
cdk synth                        # writes cdk.out/ (git-ignored)
```

**Not included:** deploy. The Batch VPC here is created in the stack, not looked up, so synth works without an account.
