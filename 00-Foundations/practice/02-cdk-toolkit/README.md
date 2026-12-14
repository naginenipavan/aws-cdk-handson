# Practice 02 - AWS CDK Toolkit

Companion to [`00-Foundations/02-cdk-toolkit.md`](../../02-cdk-toolkit.md).

| Path | What it is |
|------|-----------|
| `app.py` | one app with one stack, `MyStack` |
| `src/cdk_stack.py` | book Code 1.6: a bucket with `DESTROY` and `auto_delete_objects` |
| `cdk.json` | tells the CLI how to run the app |

**Run:**

```bash
pip install -r requirements.txt
cdk ls        # MyStack
cdk synth     # writes cdk.out/ (git-ignored)
```

**Deploy (needs an AWS account, not run here):**

```bash
aws sso login
cdk deploy --profile <your-profile>
cdk destroy --profile <your-profile>   # always clean up
```

Without credentials, `cdk deploy` stops with `Unable to resolve AWS account to use`.
