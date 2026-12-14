# Practice 01 - Infrastructure as Code

Companion to [`00-Foundations/01-infrastructure-as-code.md`](../../01-infrastructure-as-code.md).

| Path | What it is |
|------|-----------|
| `cfn/bucket.yaml` | book Code 1.1: one bucket, plain CloudFormation |
| `cfn/bucket-complex.yaml` | book Code 1.2: encryption, lifecycle, versioning, Lambda role + policy |
| `src/cdk_stack.py` | book Code 1.6: the same single bucket in CDK |
| `src/cdk_complex_stack.py` | book Code 1.9: the complex setup in CDK |
| `app.py` | one app with `BasicStack` and `ComplexStack` |

**Run** (Python 3.9+ and the CDK CLI, `npm install -g aws-cdk`):

```bash
pip install -r requirements.txt
pip install cfn-lint
cfn-lint cfn/bucket.yaml cfn/bucket-complex.yaml   # no output = OK
cdk synth --output /tmp/cdk-out                    # or just: cdk synth
```

Nothing here is deployed. Check the synthesized YAML with `cdk synth ComplexStack`.
