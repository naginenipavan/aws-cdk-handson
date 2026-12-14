# Practice 03 - Testing CDK constructs

Companion to [`01-CDK-Building-Blocks/03-testing-constructs.md`](../../03-testing-constructs.md).

| Path | What it is |
|------|-----------|
| `src/stack.py` | book Code 1.9 bucket and role, class `MyStack` |
| `tests/conftest.py` | the session `template` fixture |
| `tests/infra/test_snapshot.py` | snapshot against `__snapshots__/test_snapshot.ambr` |
| `tests/infra/test_resource_count.py` | counts of bucket, role, policy |
| `tests/infra/test_logical_id.py` | `MyBucketF68F3FF0` must stay the same |
| `tests/infra/test_fine_grained.py` | bucket encryption, lifecycle, public-access block, versioning |
| `tests/infra/test_fine_grained_matcher.py` | same lifecycle check using `Match.any_value()` |

**Run:**

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                      # expect: 7 passed
python -m pytest --snapshot-update    # only after an intended template change
```

Expected result: **7 passed**. If you change the stack on purpose, update the snapshot and commit it. If you change it by accident, a test should fail, which is the point.

**Not included:** deployment tests (run in CI against a staging account) and LocalStack (needs a Pro auth token).
