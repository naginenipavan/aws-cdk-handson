<a id="top"></a>

# 🧪 03 - Testing CDK Constructs

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 3, book pages 25–36. Code repo: <https://github.com/Real-Life-IaC/ch-testing-cdk>
> **Contents in the book:** 3.1 Template fixture · 3.2 Snapshot · 3.3 Resource count · 3.4 Logical ID · 3.5 Fine-grained (+ matchers) · 3.6 Deployment tests · 3.7 LocalStack
> **Status:** chapter read in full. Practice in [`practice/03-testing-constructs`](practice/03-testing-constructs) **run**: 7 pytest tests pass, plus one deliberate-break check. **Not run:** deployment tests (need a real AWS account) and LocalStack (needs a Pro auth token).

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why test infrastructure](#s1) | Lesson |
| 2 | [The five kinds of test](#s2) | Lesson |
| 3 | [Template fixture](#s3) | Lesson |
| 4 | [Snapshot, resource count, logical ID](#s4) | Example |
| 5 | [Fine-grained tests and matchers](#s5) | Example |
| 6 | [Deployment tests and LocalStack](#s6) | Lesson |
| 7 | [Example: run the suite, then break it](#s7) | Example |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. Why test infrastructure

> **Infrastructure test** = a pytest that synthesizes your stack and checks the **template**, without deploying anything.

Infrastructure is code, so it deserves tests. Testing CDK is easier than testing raw Cfn, because `aws_cdk.assertions` gives you a `Template` object to query. You write normal pytest.

<br>

---

<br>

<a id="s2"></a>
## 2. The five kinds of test

| Test | Checks | Effort | Use it for |
|------|--------|--------|-----------|
| **Snapshot** | new template equals a saved baseline | very low | every stack (must-have) |
| **Resource count** | how many of each type | low | stacks that rarely change (could-have) |
| **Logical ID** | a resource's Logical ID is unchanged | low | stateful resources (must-have) |
| **Fine-grained** | exact properties of one resource | high | shared construct packages (should-have) |
| **Deployment** | the stack actually deploys | CI only | staging before prod |

> 📝 **Note:** Snapshot tests can fail after a **CDK upgrade** even if you changed nothing. Read the changelog and the diff, then accept the new baseline.

> 💡 **Tip:** the author writes the CDK code first, synthesizes it, and copies the properties from `cdk.out` into fine-grained tests. Writing the Cfn first (TDD) is harder for those.

<br>

---

<br>

<a id="s3"></a>
## 3. Template fixture

A **fixture** builds the template once per test session, so every test reuses it.

```python
# tests/conftest.py
@pytest.fixture(scope="session", name="template")
def template_fixture() -> Template:
    app = cdk.App()
    stack = MyStack(scope=app, id="TestStack")
    return Template.from_stack(stack)
```

Tests then just take `template: Template` as an argument.

<br>

---

<br>

<a id="s4"></a>
## 4. Snapshot, resource count, logical ID

**Snapshot** uses the **Syrupy** plugin:

```python
def test_template_snapshot(snapshot, template: Template):
    assert template.to_json() == snapshot
```

**Resource count** uses `pytest.mark.parametrize`:

```python
@pytest.mark.parametrize(argnames=["type", "count"], argvalues=[
    ("AWS::S3::Bucket", 1), ("AWS::IAM::Role", 1), ("AWS::IAM::Policy", 1),
])
def test_resource_count(type, count, template: Template):
    template.resource_count_is(type=type, count=count)
```

**Logical ID** checks the name, because a changed name means a replacement:

```python
def test_bucket_logical_id(template: Template):
    assert "MyBucketF68F3FF0" in template.to_json()["Resources"].keys()
```

> ⚠️ **Warning:** `auto_delete_objects=True` adds extra resources (bucket policy, custom resource, role, Lambda). Your count test will see them. Either count them or count only the resources that match a property (`resource_properties_count_is`).

<br>

---

<br>

<a id="s5"></a>
## 5. Fine-grained tests and matchers

**Fine-grained** checks the real Cfn properties of a resource:

```python
template.has_resource_properties(
    type="AWS::S3::Bucket",
    props={
        "BucketEncryption": {"ServerSideEncryptionConfiguration": [
            {"ServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]},
        "VersioningConfiguration": {"Status": "Enabled"},
        # ...
    },
)
```

You only need the properties that matter to you. If someone turns encryption off, the test fails.

**Matchers** let a value be loose. `Match.any_value()` accepts anything:

```python
"NoncurrentVersionExpiration": {"NoncurrentDays": Match.any_value()}
```

| Matcher | Use it to |
|---------|-----------|
| `absent()` | assert a field is **not** present |
| `any_value()` | accept any value |
| `array_with([...])` | check an array holds an item (e.g. a policy) |
| `object_equals({...})` | strict match, no extra keys |
| `string_like_regexp(...)` | match a string pattern |

<br>

---

<br>

<a id="s6"></a>
## 6. Deployment tests and LocalStack

**Deployment tests** run in CI: deploy to a non-production account first, and promote only if that passes. They are **not** unit tests and not end-to-end tests. They prove the stack deploys.

**LocalStack** runs AWS services on your laptop, so you can try a stack without an account:

```bash
brew install localstack/tap/localstack-cli
npm install -g aws-cdk-local          # provides cdklocal
poetry add awscli-local               # provides awslocal
docker-compose up                     # starts the LocalStack container
cdklocal deploy --profile localstack
docker-compose down
```

> ⚠️ **Warning:** the book's compose file uses the **Pro** image with an auth token. The free image needs the `-pro` part removed, and some services are not in the free tier. **Not run** here: I did not set up a LocalStack account.

<br>

---

<br>

<a id="s7"></a>
## 7. Example: run the suite, then break it

**What I built** ([`practice/03-testing-constructs`](practice/03-testing-constructs)):

- `src/stack.py`: book Code 1.9 (complex bucket + role), renamed `MyStack`
- `tests/conftest.py`: the template fixture
- `tests/infra/`: snapshot, resource count, logical ID, fine-grained, matcher tests
- `pytest.ini`: `pythonpath = .` so `src/` imports work from `tests/`

**Run:**

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                      # runs the tests
python -m pytest --snapshot-update    # first run only: create the baseline
```

**First run, before the baseline exists:**

```
FAILED tests/infra/test_snapshot.py::test_template_snapshot - AssertionError
1 failed, 6 passed
```

That failure is expected (no baseline yet). After `--snapshot-update`:

```
1 snapshot generated.
7 passed in 0.47s
```

Then the normal run with `-v`:

```
test_fine_grained.py::test_bucket PASSED
test_fine_grained_matcher.py::test_bucket_lifecycle_config PASSED
test_logical_id.py::test_bucket_logical_id PASSED
test_resource_count.py::test_resource_count[AWS::S3::Bucket-1] PASSED
test_resource_count.py::test_resource_count[AWS::IAM::Role-1] PASSED
test_resource_count.py::test_resource_count[AWS::IAM::Policy-1] PASSED
test_snapshot.py::test_template_snapshot PASSED
1 snapshot passed. 7 passed in 0.41s
```

The snapshot is in `tests/infra/__snapshots__/test_snapshot.ambr`. **Commit it.**

**Break check** (in a scratch copy, not the practice folder): I removed `encryption=s3.BucketEncryption.S3_MANAGED`:

```
FAILED tests/infra/test_fine_grained.py::test_bucket
FAILED tests/infra/test_snapshot.py::test_template_snapshot
2 failed, 5 passed
```

The resource-count and logical-ID tests still pass, because the bucket still exists under the same name. Only the tests that look at properties catch it. That is the point of having both kinds.

> 💡 **Tip:** add a `has_resource_properties` test for every security setting you care about (encryption, public-access block, versioning). Those are the ones that silently break.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
SETUP
fixture (session)     synth once: Template.from_stack(stack)
pytest.ini            pythonpath = .
baseline              python -m pytest --snapshot-update  (commit __snapshots__)

TESTS
snapshot              template.to_json() == snapshot
resource count        template.resource_count_is(type=..., count=...)
logical id            "MyBucketF68F3FF0" in Resources
fine-grained          template.has_resource_properties(type=..., props={...})
matcher               Match.any_value(), array_with, object_equals, absent

RUN
python -m pytest -v
python -m pytest --snapshot-update    (after an intended change)

NOT UNIT TESTS
deployment test       deploy to staging in CI, then prod
LocalStack            cdklocal deploy (local AWS emulator)

REMEMBER
auto_delete_objects adds resources
renamed logical id = replacement
snapshot fails after CDK upgrades too
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
