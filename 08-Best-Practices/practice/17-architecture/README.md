# Practice 17 - Architecture best practices

Companion to [`08-Best-Practices/17-architecture-best-practices.md`](../../17-architecture-best-practices.md).

| Path | What it is |
|------|-----------|
| `infra/sharing/bad_stack.py` | Book 17.7: stacks cross-referenced by passing a bucket object (the pattern to avoid) |
| `infra/sharing/stack.py` | Book 17.9: producer writes the ARN to SSM, consumer reads it with `value_for_string_parameter` |
| `infra/colocated/stack.py`, `app/` | Book 17.5–17.6: Docker Lambda built from `app/` by CDK, bucket name passed as an env var |
| `app/Dockerfile`, `app/lambda/main.py` | **Placeholders** for the book's Lambda code (no real dependencies) |
| `infra/config.py`, `infra/config_stack.py` | Book 17.12.2: dataclass configuration |
| `app.py` | Sandbox and staging instances of the same stacks, each pinned to its account (book 17.10) |
| `cdk.context.json` | AZ names for the placeholder accounts (not read from AWS) |
| `tests/test_architecture.py` | 9 tests, including the env-agnostic stack |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                          # expect 9 passed
cdk synth                                 # expect rc 0 (Docker images are staged, not built)
cfn-lint cdk.out/*.template.json          # expect rc 4: W3005 warnings only
```

**Not included:** deploys, Docker builds, the real Lambda code, the multi-account Organization, and the 500-resource limit (not reached here).
