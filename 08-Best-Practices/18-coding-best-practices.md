<a id="top"></a>

# 🧹 18 - Coding Best Practices

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 18, book pages 281–311.
> **Priority:** high. These rules prevent the replacement and naming problems that hit production stacks.
> **Running example:** one stack with a bucket, an SSM parameter, a security group, an alarmed function and a retained bucket.
> **Status:** chapter read in full. Practice in [`practice/18-coding`](practice/18-coding): **18 tests pass**, CLI synth rc 0, cfn-lint warnings only. **Not run:** any deploy, a real alarm firing, or a stateful refactor on a live stack.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Stage- and region-agnostic names](#s1) | Lesson |
| 2 | [Hierarchical names](#s2) | Lesson |
| 3 | [Physical names and logical IDs](#s3) | Lesson |
| 4 | [Tags](#s4) | Lesson |
| 5 | [Everything is a construct, but not too much](#s5) | Lesson |
| 6 | [Explicit arguments](#s6) | Lesson |
| 7 | [Alarms inside constructs](#s7) | Lesson |
| 8 | [Arguments, not environment variables](#s8) | Lesson |
| 9 | [Stateful resources and logical IDs](#s9) | Lesson |
| 10 | [Context and lookups](#s10) | Lesson |
| 11 | [Grants, removal policies and log retention](#s11) | Lesson |
| 12 | [Example: what was built and tested](#s12) | Example |
| 13 | [Problems found in the book](#s13) | Lesson |
| 14 | [What was not run](#s14) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Stage- and region-agnostic names

> **Rule:** a parameter or secret name must not contain the stage or region. The same name holds a different value in each account.

Putting `sandbox` in a name forces string manipulation in the code and breaks multi-region deploys. Reference the resource, and let the account decide the value.

> 👉 SSM parameters are regional. The same name in two regions can hold two values, so do not add the region to the name.

<br>

---

<br>

<a id="s2"></a>
## 2. Hierarchical names

Use one pattern for every parameter and secret (the examples are my own):

| Kind | Pattern | Example |
|------|---------|---------|
| Parameter | `/<stack>/<construct>/<resource>/<property>` | `/platform/access-logs/bucket/arn` |
| Secret | `/<stack>/<construct>/<secret-type>/<secret-name>` | `/airflow/connections/slack` |

Let CDK name the secrets it creates (for example for an RDS cluster). Only write names for secrets you import.

<br>

---

<br>

<a id="s3"></a>
## 3. Physical names and logical IDs

**Physical names.** Do not set `bucket_name` or `security_group_name`. A hard-coded name makes a second deploy in another account or region fail. A changed name forces a replacement, and the replacement fails because the name is taken. Let CDK generate names.

**Logical IDs.** Use **PascalCase**. CloudFormation strips dashes and underscores, so `this-bucket-has-an-awful-logical-id` becomes `thisbuckethasanawfullogicalid...`. Do not repeat the parent's name in a child's ID.

```python
s3.Bucket(scope=self, id="ThisBucketHasAGoodLogicalId")   # reads well in the console
```

<br>

---

<br>

<a id="s4"></a>
## 4. Tags

Tag each stack once with a small, consistent set. Tags cascade to every child construct. Activate **cost allocation tags** in Billing so you can filter costs by tag (the book cites AWS's cost allocation guide).

<br>

---

<br>

<a id="s5"></a>
## 5. Everything is a construct, but not too much

Put logical units into constructs (for example a static site), and use stacks only to deploy them. The book names two levels above L2:

| Prefix | Meaning |
|--------|---------|
| `B1` | A reusable pattern that groups L2 constructs. No business logic. |
| `B2` | A business-specific construct. The highest level before a stack. |

> ⚠️ **Pitfall:** deep factories and builders hide the L2 resources. A reader must follow many files to find what is deployed.

<br>

---

<br>

<a id="s6"></a>
## 6. Explicit arguments

CDK defaults can change between versions, and feature flags can flip them. State the properties that matter, such as `block_public_access`, `encryption` and `removal_policy`. A reviewer then sees the intent without reading the L2 source.

> ✅ **Better:** add a snapshot test. It catches an unexpected default change before deploy.

> ⚠️ **Pitfall:** "explicit" does not mean "current". The book's `access_control=PRIVATE` is a **legacy** property, and cfn-lint warns about it (W3045). Use a separate bucket policy instead.

<br>

---

<br>

<a id="s7"></a>
## 7. Alarms inside constructs

Create the metrics and alarms in the same construct as the resource. A Lambda construct then always has an error alarm, and the alarm notifies an SNS topic.

<br>

---

<br>

<a id="s8"></a>
## 8. Arguments, not environment variables

Reading `os.getenv` inside a construct hides the configuration, makes tests harder, and ties the code to the machine it runs on. Read environment variables once, at the top of the app, and pass the values in as arguments.

```python
# problem: memory_size=int(os.getenv("LAMBDA_MEMORY_SIZE"))  -> TypeError when unset
# better:  def __init__(self, scope, id, memory_size: int) -> ...
```

For many arguments, group them in a `TypedDict` or a dataclass.

<br>

---

<br>

<a id="s9"></a>
## 9. Stateful resources and logical IDs

A logical ID decides whether CloudFormation replaces a resource. Renaming an ID, or moving a resource to another construct or stack, creates a new resource and orphans the old one. For a database, that can mean lost data.

| Change | Result |
|--------|--------|
| Rename the logical ID of a bucket | New bucket, old one orphaned |
| Move a table to another construct | New table with a new ID, old one orphaned |
| Rename a parent construct | Every child is replaced |

Protect stateful resources:

- Set `RETAIN` on each one.
- Write a test that asserts the logical ID, and add a snapshot test.

```python
template.has_resource("AWS::S3::Bucket", {"DeletionPolicy": "Retain"})
assert "MyBucketF68F3FF0" in template.to_json()["Resources"]
```

<br>

---

<br>

<a id="s10"></a>
## 10. Context and lookups

CDK caches some values in `cdk.context.json` during synth (for example availability zones, or the result of a lookup). Without that file, two synths can produce different templates.

**Rules:**

1. **Commit `cdk.context.json`.** It keeps every synth the same.
2. **Pass the context to tests.** A pytest fixture merges `cdk.context.json` with the `cdk.json` context (in the practice's `conftest.py`).
3. **Avoid lookups for SSM.** `value_from_lookup` stores the value in the context, so a changed parameter is not picked up. `value_for_string_parameter` makes a reference that is read at deploy time.

> ⚠️ **Pitfall:** some resources, such as `Vpc`, need a lookup. CDK cannot avoid it for them. Commit their context, and refresh it on purpose.

<br>

---

<br>

<a id="s11"></a>
## 11. Grants, removal policies and log retention

**Grants.** `bucket.grant_read(fn)` adds only the actions needed. Hand-written wildcard policies are harder to audit and often too broad.

**Removal policies and termination protection.** Set `RETAIN` on stateful resources. Set `termination_protection=True` on the stack, so `cdk destroy` and console deletes need an extra step.

**Log retention.** CDK keeps logs forever by default. Set a retention on every log group. The book's `log_retention` argument is deprecated here and creates a `Custom::LogRetention` resource. An explicit `LogGroup(retention=...)` is the clearer choice.

<br>

---

<br>

<a id="s12"></a>
## 12. Example: what was built and tested

One stack, `Coding-sandbox`, with every rule above that can be checked offline.

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **18 passed** |
| Parameter name has no stage or region, and follows the hierarchy | passes |
| Explicit bucket: public access block, versioning, encryption, bucket-owner enforced | passes |
| Dashes removed from logical IDs; PascalCase `MyBucketF68F3FF0` kept | passes |
| Security group has no `GroupName` | passes |
| Stack tags reach the bucket | passes |
| Alarm: threshold 0, greater-than, actions set | passes |
| Stateful bucket: logical ID stable, `DeletionPolicy: Retain` | passes |
| Construct takes memory as an argument; env var has no effect | passes |
| **Error case:** the "problem" construct raises `TypeError` when its env var is unset | passes |
| Termination protection on the stack | passes |
| `grant_read` adds `s3:GetObject*` only, no put, delete or `s3:*` | passes |
| Explicit log group retention 30 days | passes |
| `value_for_string_parameter` creates a template parameter | passes |
| Fixture loads the committed context | passes |
| `cdk synth` (CLI) | rc 0 |
| `cfn-lint` | rc 4: W3005 (dependency), W3045 (legacy `AccessControl`) |

<br>

---

<br>

<a id="s13"></a>
## 13. Problems found in the book

| Problem | What was done |
|---------|---------------|
| `access_control=PRIVATE` in the "explicit" example is a legacy property | Kept in the practice, flagged by cfn-lint (W3045) and noted in section 6 |
| `log_retention` is deprecated here and creates a different resource | The practice uses an explicit log group |

<br>

---

<br>

<a id="s14"></a>
## 14. What was not run

- **No deploy.** No stack, bucket, parameter or alarm exists in an account.
- **No alarm firing.** The SNS topic ARN is read from SSM, but the topic is not created.
- **No replacement test on a real stack.** Logical ID tests show that a rename *would* replace the bucket. They do not prove what happens on a live account.
- **Unverified:** the snapshot test pattern. The practice shows a logical-ID test, not a full snapshot.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**Why avoid environment names in parameter names?**
The same name then holds a different value in each account, so the code does not change between stages.

**What happens if you rename a bucket's logical ID?**
CloudFormation creates a new bucket and orphans the old one. For stateful resources, that can lose data, so retain them and test the ID.

**Why commit `cdk.context.json`?**
It stops AZ values and lookups changing between synths, which would otherwise replace subnets or instances without a code change.

**Why use a grant instead of a policy?**
A grant adds only the actions the target needs, and it keeps the wiring in CDK, so you do not maintain the IAM JSON yourself.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
NAMES
parameters: /<stack>/<construct>/<resource>/<property>  (no stage, no region)
secrets:    /<stack>/<construct>/<type>/<name>
no physical names; PascalCase logical IDs

TAGS
owner, repo, cost-center, service on the stack (cascade)

CONSTRUCTS
B1 = reusable pattern, B2 = business level, no deeper
one job per construct; no conditional API types

EXPLICIT
state block_public_access, encryption, removal_policy, versioned
access_control is legacy (cfn-lint W3045)

ALARMS
built into the construct, SNS action

CONFIG
arguments or dataclass, never os.getenv inside a construct

STATEFUL
RETAIN, test the logical ID, never rename or move
termination_protection=True on the stack

CONTEXT
commit cdk.context.json
fixture merges cdk.context + cdk.json context
value_for_string_parameter, not value_from_lookup

GRANTS AND LOGS
grant_read / grant_write, not wildcard policies
explicit LogGroup(retention=...); log_retention is deprecated

NOT RUN
deploy, alarm firing, live replacement test
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
