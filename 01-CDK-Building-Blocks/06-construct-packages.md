<a id="top"></a>

# 📚 06 - Construct Packages

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 6, book pages 60–65. Code repo: <https://github.com/Real-Life-IaC/cdk-constructs>
> **Contents in the book:** the case for packaging constructs · extending `s3.Bucket` into `OrgBucket` · semantic versioning and major-version tags · 6.1 sharing a public construct (Construct Hub)
> **Status:** chapter read in full. Practice in [`practice/06-construct-packages`](practice/06-construct-packages): **4 package tests + 1 consumer test pass**, and the consumer app **synthesizes with the CDK CLI**. **Not run:** publishing to GitHub, installing from a Git tag (`poetry add git+…`), and deploy. I used a local editable install instead.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why package constructs](#s1) | Lesson |
| 2 | [Extend a construct: `OrgBucket`](#s2) | Lesson |
| 3 | [Versioning: pin the major, not the patch](#s3) | Lesson |
| 4 | [Example: package, consume, synth](#s4) | Example |
| 5 | [Error path: the lookup with no context](#s5) | Example |
| 6 | [Public constructs and Construct Hub](#s6) | Lesson |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. Why package constructs

> **Construct package** = a library of your own CDK constructs, shared by several projects. It is installed like any other Python package.

A construct that appears in many repos (an S3 bucket is the first one) should be written **once**:

| Benefit | Why |
|---------|-----|
| Less repetition | every project gets the same bucket, with no copy-paste |
| Security fixes in one place | update the package, then each project upgrades |
| Standards by default | your defaults sit on top of the AWS L2 construct |
| Shared across teams | others do not need to learn every security detail |

> 📝 **Note:** the package is a helper for standards, not a compliance guarantee. It makes the right thing the easy thing.

<br>

---

<br>

<a id="s2"></a>
## 2. Extend a construct: `OrgBucket`

The book subclasses the AWS `s3.Bucket` and sets the org defaults inside `__init__`:

```python
class OrgBucket(s3.Bucket):
    def __init__(self, scope, id, use_default_lifecycle_rules=True, **kwargs):
        super().__init__(
            scope=scope, id=id,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            object_ownership=s3.ObjectOwnership.BUCKET_OWNER_ENFORCED,
            server_access_logs_bucket=access_logs_bucket,
            server_access_logs_prefix="S3Logs/",
        )
        if use_default_lifecycle_rules:
            self.add_lifecycle_rule(...)
```

Each project then writes just:

```python
OrgBucket(scope=self, id="MyBucket")
```

| Default | Where it comes from |
|---------|--------------------|
| encryption, public-access block, versioning, ownership | the `super().__init__` call |
| access logs | an SSM parameter `/org-platform/access-logs/bucket/arn`, read with a **lookup** |
| lifecycle rules | `add_lifecycle_rule` (switch off with `use_default_lifecycle_rules=False`) |

> ⚠️ **Warning:** an SSM **lookup** runs at synth time and needs the account and region. The value is cached in `cdk.context.json`. Commit that file, as chapter 1 said.

<br>

---

<br>

<a id="s3"></a>
## 3. Versioning: pin the major, not the patch

Use **Semantic Versioning** (`MAJOR.MINOR.PATCH`) for every tag:

| Change | Bump | Consumer effect |
|--------|------|-----------------|
| fix, no API change | PATCH (`0.2.4`) | safe |
| new feature, old code still works | MINOR (`0.3.0`) | safe |
| breaking change | MAJOR (`1.0.0`) | consumers must opt in |

The book's trick: a CI action moves a **major tag** (`v0`) to the newest release in that major. Consumers pin `v0`, so they get new minor and patch releases without editing their files. When a breaking change ships, the old major tag stops moving, and consumers upgrade on their own schedule.

```bash
poetry add git+https://github.com/Real-Life-IaC/cdk-constructs#0   # pin the major tag
```

> 💡 **Tip:** pinning to `0.2.3` means editing every project on each release. Pinning to the major tag avoids that.

<br>

---

<br>

<a id="s4"></a>
## 4. Example: package, consume, synth

**What I built** ([`practice/06-construct-packages`](practice/06-construct-packages)):

| Folder | Contents |
|--------|----------|
| `constructs_package/` | `pyproject.toml` (version `0.1.0`), `org_s3/bucket.py` (`OrgBucket`), `tests/test_org_bucket.py` |
| `sharing_constructs/` | a consumer app: `app.py`, `stack.py`, `cdk.json`, a committed `cdk.context.json`, `tests/test_stack.py` |

**Changes from the book**, so it runs without AWS:

| Book | Practice | Why |
|------|----------|-----|
| package path `constructs_package.org_s3` | top-level package `org_s3` | simpler `pip install -e` |
| Poetry + Git tag | `setuptools` + `pip install -e ./constructs_package` | runs locally, no tag needed |
| SSM lookup with no fixed account | the app sets `env=111111111111/us-east-1` and commits a matching context entry | lookups need a fixed account and region |
| `f"{ id} AccessLogsBucket"` | `f"{id}AccessLogsBucket"` | a space in a construct id is not needed |

**Run:**

```bash
pip install -e ./constructs_package
cd sharing_constructs && python -m pytest        # consumer test
cd constructs_package && python -m pytest        # package tests
cdk synth                                        # consumer app
```

**Package tests** (4 pass): defaults are enforced (encryption, public access block, versioning, ownership, access-log prefix); the default lifecycle rule is present; `use_default_lifecycle_rules=False` removes it; one bucket is created.

**Consumer test** (1 pass): the stack gets exactly one bucket with versioning on.

**Real CLI synth** (`cdk synth`, `SharingConstructs` stack):

```
LoggingConfiguration: {'DestinationBucketName': 'org-access-logs-example', 'LogFilePrefix': 'S3Logs/'}
Lifecycle rules:      AbortIncompleteMultipartUpload, NoncurrentVersionTransitions, Status, Transitions
Buckets:              MyBucketF68F3FF0
```

The org defaults reach the template without the consumer writing them.

> 📝 **Note:** the consumer test passes the lookup value to `cdk.App(context=...)` because a test does not read `cdk.context.json`. The CLI does read it.

<br>

---

<br>

<a id="s5"></a>
## 5. Error path: the lookup with no context

I copied the consumer app to scratch, deleted `cdk.context.json`, and ran `cdk synth`:

```
rc=1
ArnsMustStartWithArn: ARNs must start with "arn:" and have at least 6 components:
dummy-value-for-/org-platform/access-logs/bucket/arn
```

Without the cached value, CDK puts a **dummy** string in its place, and the ARN check fails. The fix: run `cdk synth` once with AWS credentials to fill `cdk.context.json`, then commit it. That is why the context file is part of the code.

<br>

---

<br>

<a id="s6"></a>
## 6. Public constructs and Construct Hub

- The **Construct Hub** (<https://constructs.dev>) lists public high-level constructs in many languages.
- The book's advice for a **public** construct: write it in **TypeScript**. CDK uses **JSII** to generate bindings for Python, Java, Go and .NET. A Python-only construct stays a Python-only construct.

> 💡 **Tip:** check the Construct Hub or the official L2 list **before** you write a construct. Someone may have solved it already.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
PACKAGE
class OrgBucket(s3.Bucket):   extend the L2, set org defaults in __init__
pyproject.toml                name, version (semver), dependencies
pip install -e ./package      local editable install
pip install git+...#0          pin the MAJOR tag (book approach)

VERSIONS
MAJOR.MINOR.PATCH
PATCH  fix          MINOR  feature   MAJOR  breaking
move the major tag with CI; consumers pin the major

CONSUMER
OrgBucket(scope=self, id="MyBucket")
commit cdk.context.json   (SSM lookups are cached there)

GOTCHAS
lookups need env (account + region) or cached context
no context -> "dummy-value-for-..." error at synth
public constructs: write in TypeScript (JSII)
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
