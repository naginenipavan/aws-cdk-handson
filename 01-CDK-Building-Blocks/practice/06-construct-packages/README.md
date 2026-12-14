# Practice 06 - Construct packages

Companion to [`01-CDK-Building-Blocks/06-construct-packages.md`](../../06-construct-packages.md).

| Path | What it is |
|------|-----------|
| `constructs_package/` | the shared package `org-s3` with `OrgBucket` (version `0.1.0`) |
| `constructs_package/tests/` | 4 tests for the org defaults |
| `sharing_constructs/` | a consumer app that uses `OrgBucket` |
| `sharing_constructs/cdk.context.json` | cached SSM lookup value (commit this) |
| `sharing_constructs/tests/` | 1 consumer test |

**Run:**

```bash
pip install -e ./constructs_package
(cd constructs_package && python -m pytest)     # expect 4 passed
(cd sharing_constructs && python -m pytest)     # expect 1 passed
(cd sharing_constructs && cdk synth)            # uses cdk.context.json
```

**Error case to try:** delete `sharing_constructs/cdk.context.json` and run `cdk synth`. You get `ArnsMustStartWithArn … dummy-value-for-/org-platform/access-logs/bucket/arn`.

**Not included:** publishing and installing from a Git tag (`pip install git+…#0`).
