# Practice 18 - Coding best practices

Companion to [`08-Best-Practices/18-coding-best-practices.md`](../../18-coding-best-practices.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/b1/explicit_bucket.py` | Book 18.3.4: every relevant bucket property written out |
| `infra/constructs/b1/alarmed_function.py` | Book 18.3.5: a function construct that builds its own error alarm and SNS action. Also the book's "problem" function (18.3.6) |
| `infra/stack.py` | One stack with tags, an agnostic SSM name, a retained bucket, a nameless security group, grants, termination protection |
| `infra/constants.py` | Placeholder IDs and the SSM alarm topic parameter |
| `cdk.json`, `cdk.context.json` | Committed context (AZs for the placeholder account) |
| `tests/conftest.py` | Book 18.5.2 fixtures: merge `cdk.context.json` with `cdk.json` context |
| `tests/test_coding.py` | 18 tests, one for each checkable rule, plus the "problem" error case |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                          # expect 18 passed
cdk synth                                 # expect rc 0
cfn-lint cdk.out/Coding-sandbox.template.json   # expect rc 4: W3005, W3045 (see note)
```

**Not included:** deploys, the alarm actually firing, the SNS topic (its ARN is only read, not created), and any real stateful database.
