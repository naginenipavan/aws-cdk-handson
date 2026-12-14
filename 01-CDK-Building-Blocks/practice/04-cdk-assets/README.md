# Practice 04 - CDK assets

Companion to [`01-CDK-Building-Blocks/04-cdk-assets.md`](../../04-cdk-assets.md).

| Path | What it is |
|------|-----------|
| `app.py` | three stacks in one app |
| `src/stack.py` | `AssetsStack`: file asset, folder asset with `exclude`, outputs, role grant, ECR image asset |
| `src/stack_s3_lambda.py` | `S3LambdaStack`: Lambda code from a folder |
| `src/stack_docker_lambda.py` | `DockerLambdaStack`: Lambda from a Docker image |
| `assets/` | sample files; `static_site/notes.md` is there to test the `*.md` exclude |
| `bootstrap/bootstrap_policy.json` | Allow-all + Deny policy for the CDK deploy role |

**Run (no AWS needed):**

```bash
pip install -r requirements.txt
cdk ls
cdk synth                                # writes cdk.out/
python3 -m json.tool bootstrap/bootstrap_policy.json > /dev/null && echo OK
```

**Not run here:** `cdk bootstrap`, `cdk deploy`, `docker build`. Those need an AWS account, and Docker for the image.
