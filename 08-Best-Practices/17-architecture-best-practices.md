<a id="top"></a>

# 🏛️ 17 - Architecture Best Practices

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 17, book pages 249–280.
> **Priority:** high. The book calls this the most important part. It explains why the earlier chapters are built the way they are.
> **Running example:** a bucket and a Lambda shared between a producer and a consumer stack, in sandbox and staging accounts.
> **Status:** chapter read in full. Practice in [`practice/17-architecture`](practice/17-architecture): **9 tests pass**, CLI synth rc 0, cfn-lint warnings only. **Not run:** any deploy, Docker build, the Organization, or the console permission matrix.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Keep it simple: the Minimum Viable Stack](#s1) | Lesson |
| 2 | [AWS Well-Architected](#s2) | Lesson |
| 3 | [Everything as code and least-privilege console access](#s3) | Lesson |
| 4 | [Infra and app code in one repo](#s4) | Lesson |
| 5 | [One app, one repo](#s5) | Lesson |
| 6 | [The platform repo](#s6) | Lesson |
| 7 | [Single stack pattern](#s7) | Lesson |
| 8 | [Sharing resources between stacks](#s8) | Lesson |
| 9 | [Shared constructs](#s9) | Lesson |
| 10 | [Multi-account strategy](#s10) | Lesson |
| 11 | [Permissions and configuration through code](#s11) | Lesson |
| 12 | [Example: what was built and tested](#s12) | Example |
| 13 | [Problems found in the book](#s13) | Lesson |
| 14 | [What was not run](#s14) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Keep it simple: the Minimum Viable Stack

> **Minimum Viable Stack (MVS)** = the fewest resources and settings that make the app work. Add more only when a real requirement asks for it.

L2 constructs already set safe defaults, so an MVS is short. Extras such as caches or firewalls come when a requirement asks for them.

> ⚠️ **Pitfall:** do not build a shared construct package before a pattern repeats.

<br>

---

<br>

<a id="s2"></a>
## 2. AWS Well-Architected

The Well-Architected Framework is a set of pillars and whitepapers. CDK helps you apply it. Some practices are built into L2 and L3 constructs. You add the rest yourself.

<br>

---

<br>

<a id="s3"></a>
## 3. Everything as code and least-privilege console access

Avoid console changes. A change made in the console is invisible to the code, so the code stops being the single source of truth.

The book's permission matrix (Table 17.1):

| Group | Sandbox | Staging | Production |
|-------|---------|---------|------------|
| Developers | full | specific | read |
| Power-users | full | broad | specific |
| Administrators | full | full | broad |

> 👉 Let people prototype in the sandbox. Keep staging and production code-only.

The book replaces this admin permission set with one built in CDK (chapter 8).

<br>

---

<br>

<a id="s4"></a>
## 4. Infra and app code in one repo

Keep the infra and the runtime code in one repository. The `app/` folder holds the runtime code and its Dockerfile. CDK builds that folder into the Lambda image.

```mermaid
flowchart LR
    REPO[One repo] --> INFRA[infra/ stack.py]
    REPO --> APP[app/ Dockerfile + lambda]
    APP -->|from_image_asset| ECR[(ECR, via CDK)]
    INFRA -->|BUCKET_NAME env var| FN[Lambda]
    ECR --> FN
```

Two patterns from the book:

- **Packaging:** `DockerImageFunction.from_image_asset(directory="app")` makes CDK build, tag and push the image at deploy time. It needs bootstrap.
- **Sharing:** pass the bucket name as an environment variable, so the runtime code never hard-codes it.

> ✅ **Better:** the Lambda reads `BUCKET_NAME` with `os.getenv`, so renaming the bucket needs no code change.

<br>

---

<br>

<a id="s5"></a>
## 5. One app, one repo

> **CDK app** = a group of resources that deploy together and serve one purpose.

Do not put several CDK apps in one repo. A change to one app can deploy the others, deployments get slower, and one bug blocks every deploy. Split repos by business domain, and import shared resources from the other repo.

> ⚠️ **Pitfall:** do not put a VPC inside a product's stack to save time. It is a shared resource, and moving it later replaces it.

<br>

---

<br>

<a id="s6"></a>
## 6. The platform repo

A platform stack owns the shared foundations: the VPC, subnets, hosted zones, KMS key, CloudTrail, Transit Gateway and VPN. It exports the ARNs to SSM, and other stacks read them.

> 👉 Most foundations change rarely. That is why they belong in one central place.

<br>

---

<br>

<a id="s7"></a>
## 7. Single stack pattern

Keep the infra in one stack when you can. Break the rule for:

| Reason | Example |
|--------|---------|
| Stateful vs stateless | Database in one stack, Lambdas in another, so stateless parts redeploy freely |
| Two apps, one runtime | An API and its documentation site |

Stacks have a **500-resource limit**. Large apps hit it, so split the app or use nested stacks.

<br>

---

<br>

<a id="s8"></a>
## 8. Sharing resources between stacks

**Antipattern: cross-referencing.** Passing a bucket object from one stack to another makes CloudFormation create an export and an import. That is a hard dependency:

| Problem | Effect |
|---------|--------|
| The bucket cannot be replaced | The consumer uses its ARN |
| The producer cannot be deleted | The consumer still imports it |
| Both stacks need one app | Forces a monolith |

**Better: share through SSM.** The producer writes the ARN to an SSM parameter. The consumer reads it with `value_for_string_parameter`. The two stacks are then a **soft dependency**:

```python
# producer
ssm.StringParameter(scope=self, id="MyBucketArnParameter",
                    string_value=self.bucket.bucket_arn,
                    parameter_name="/my-app/my-bucket/arn")

# consumer
bucket_arn = ssm.StringParameter.value_for_string_parameter(
    scope=self, parameter_name="/my-app/my-bucket/arn")
bucket = s3.Bucket.from_bucket_arn(scope=self, id="MyBucket", bucket_arn=bucket_arn)
```

The cost: you must deploy the producer first, and CDK no longer orders the deploys for you.

> 👉 Share through SSM, not through Python objects. Replacing the bucket then updates the parameter, and the consumer picks it up next deploy.

<br>

---

<br>

<a id="s9"></a>
## 9. Shared constructs

A shared package saves time and keeps stacks consistent. The book's advice:

- Document it.
- Use semantic versioning when you release new versions.

<br>

---

<br>

<a id="s10"></a>
## 10. Multi-account strategy

The book's layout:

```mermaid
flowchart TB
    ROOT[Root] --> MGMT[Management: Identity Center, VPN, TGW]
    ROOT --> WL[Workloads OU]
    WL --> PROD[Production: higher environments]
    WL --> LOW[Lower environments OU]
    LOW --> STG[Staging]
    LOW --> SBX[Sandbox]
```

Start with one account per stage: production, staging and sandbox. All engineers share one sandbox. If teams compete for it, split the stacks, or create one sandbox account per team.

**One stack, many accounts.** Instantiate the same stack once per account, each with its own `env`:

```python
MyStack(scope=app, id="MyStack-Sandbox", env=cdk.Environment(account="123456789012", region="us-east-1"))
MyStack(scope=app, id="MyStack-Staging", env=cdk.Environment(account="123123123123", region="us-east-1"))
```

> ⚠️ **Pitfall:** without `env`, CDK uses the credentials you have active. The stack can land in the wrong account. The practice shows this: an env-agnostic VPC takes its zones from the deployer's account at deploy time.

<br>

---

<br>

<a id="s11"></a>
## 11. Permissions and configuration through code

**Configuration.** Keep configuration in code, not in files. Use one of two approaches:

| Approach | When |
|----------|------|
| Pass arguments | A few settings |
| A dataclass with defaults | Many settings, or several services |

Do not use YAML files or environment variables for configuration. The book's reason: you lose the benefits of a high-level language, such as type checks and complex types like `logs.RetentionDays`.

```python
@dataclass
class MicroserviceConfig:
    lambda_memory: int = 256
    lambda_timeout_seconds: int = 30
    lambda_log_retention: logs.RetentionDays = logs.RetentionDays.THREE_MONTHS
```

<br>

---

<br>

<a id="s12"></a>
## 12. Example: what was built and tested

The practice has four stacks per account pair: sharing (producer and consumer), and co-located and configured stacks.

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **9 passed** |
| Cross-referencing creates an export and an `Fn::ImportValue` | passes |
| SSM sharing creates no export and no import | passes |
| Consumer reads the ARN as an SSM parameter type | passes |
| Docker Lambda built from `app/`, bucket name from `Ref` | passes |
| Lambda gets write actions on its bucket | passes |
| Each account instance pinned to its own account | passes |
| **Error case:** stack without `env` takes zones at deploy time (`Fn::GetAZs: ""`) | passes |
| Dataclass defaults and overrides | passes |
| Configured stack applies dataclass values, and log group retention | passes |
| `cdk synth` (CLI), all six templates | rc 0 |
| `cfn-lint` | rc 4: W3005 only (dependency already enforced) |

<br>

---

<br>

<a id="s13"></a>
## 13. Problems found in the book

| Problem | What was done |
|---------|---------------|
| The book's Dockerfile runs `poetry export` to create `requirements.txt` | The practice uses a placeholder Dockerfile, so it does not need Poetry |
| `log_retention` is deprecated in this CDK version and creates a `Custom::LogRetention` resource | The practice uses an explicit `LogGroup` with retention (see chapter 18) |
| The book's configuration example passes `email_service_lambda_timeout_seconds=30` and the next line is missing a comma | Shown as written here; not run |

<br>

---

<br>

<a id="s14"></a>
## 14. What was not run

- **No deploy**, so no bucket, Lambda or SSM parameter exists in an account.
- **No Docker build**. `cdk synth` only stages the image assets.
- **No multi-account Organization** and no Identity Center permission sets.
- **Not checked:** the 500-resource limit. It is a CloudFormation limit, so it appears at deploy time.
- **Unverified:** the permission matrix. It is a design, and the practice does not create the groups.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**What is a Minimum Viable Stack?**
The smallest set of resources and settings that makes the app work. You add complexity only when a requirement asks for it.

**How do stacks share a resource without a hard dependency?**
The producer writes the value to an SSM parameter, and the consumer reads it with `value_for_string_parameter`.

**Why keep infra and app code in one repo?**
CDK can build and push the runtime image, and the app can read infra values such as the bucket name without hard-coding them.

**How do you deploy the same stack to several accounts?**
Instantiate it once per account, each with its own `env`, so every account gets the same resources.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
PRINCIPLES
MVS first, add complexity when needed
one CDK app per repo, split by business domain
one stack when you can; 500-resource limit

INFRA AND APP
app/ = runtime (own pyproject.toml), infra/ = CDK
DockerImageFunction.from_image_asset(directory="app")
share values as env vars, never hard-code

SHARING STACKS
never cross-reference (Fn::ImportValue = hard dependency)
producer: StringParameter to SSM
consumer: value_for_string_parameter

ACCOUNTS
one stack class, one instance per account
always set env (else the deployer's account decides)

CONFIG
arguments or a dataclass with defaults
no YAML, no environment variables

GOTCHAS
log_retention is deprecated (creates Custom::LogRetention)
the SSM read creates a deploy-time dependency only

NOT RUN
deploy, Docker build, Organization, permission matrix
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
