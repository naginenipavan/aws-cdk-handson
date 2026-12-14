<a id="top"></a>

# 🧱 09 - The Platform Stack

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 9, book pages 92–116. Code repo: <https://github.com/Real-Life-IaC/ch-platform>
> **Priority:** high. Every later stack reads the SSM parameters this one writes.
> **Status:** chapter read in full. Practice in [`practice/09-platform-stack`](practice/09-platform-stack): **9 tests pass**, both stages **synthesize**, and cfn-lint gives **warnings only**. **Not run:** deploy. The stack creates a VPC, NAT gateways and a CloudTrail trail, which cost money.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [What the platform stack creates](#s1) | Lesson |
| 2 | [Shared KMS key](#s2) | Lesson |
| 3 | [GitHub OIDC: no access keys](#s3) | Lesson |
| 4 | [Audit trail and access logs](#s4) | Lesson |
| 5 | [VPC and subnet plan](#s5) | Lesson |
| 6 | [Alarms: topics that fan out](#s6) | Lesson |
| 7 | [Example: build, test, synth](#s7) | Example |
| 8 | [Error path: a CIDR too small for the plan](#s8) | Example |
| 9 | [What was not run](#s9) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. What the platform stack creates

> **Platform stack** = the shared foundation of one AWS account: key, audit, network, alarms and deploy trust.

| Construct | Creates | Why it matters |
|-----------|---------|----------------|
| `StringParameter` | SSM `/platform/stage` | other apps read the stage from here |
| `B2Kms` | KMS key (rotation on) | one default key for encryption |
| `B2GithubOidc` | OIDC provider and deployer role | pipelines log in without keys |
| `B2Cloudtrail` | S3 bucket and trail | records API activity |
| `B2AccessLogs` | S3 bucket with log policies | receives S3 and ELB access logs |
| `B2Network` | VPC, subnets, NAT, flow logs | the network every service runs in |
| `B2Alarms` | SNS topics and a billing alarm | sends alarms to teams |

The book builds it from **B2** constructs (one per concern) over **B1** blocks, and passes the stage, CIDR, AZ count and NAT count as arguments.

> 👉 One stack per account, and every resource is a small construct you can test alone.

<br>

---

<br>

<a id="s2"></a>
## 2. Shared KMS key

> **Customer managed KMS key** = a key you own and control, with rotation and a policy.

```python
self.key = kms.Key(
    scope=self, id="DefaultKey",
    alias="default-key",
    enable_key_rotation=True,
)
```

The construct also writes the key ARN and ID to SSM (`/platform/kms/default-key/arn` and `/id`), so other stacks can use the key without a lookup.

> ✅ **Better:** pass the key object to other constructs (the book does this with CloudTrail) and export only the ARN for stacks in other apps.

<br>

---

<br>

<a id="s3"></a>
## 3. GitHub OIDC: no access keys

> **OIDC** = GitHub gives each workflow a short-lived signed token. AWS checks the token and hands back temporary credentials.

```mermaid
flowchart LR
    A[GitHub Actions job] -->|signed JWT| B[AWS OIDC provider]
    B -->|checks sub claim| C[Deployer role]
    C -->|temporary credentials| A
```

The trust policy is the critical part. It matches the `sub` claim:

| Stage | Allowed `sub` pattern | Effect |
|-------|----------------------|--------|
| Production | `repo:<org>/*:environment:production` | only the production GitHub environment |
| Staging | `repo:<org>/*:environment:staging` | only the staging environment |
| Sandbox | also `repo:<org>/*:*` | any branch may deploy |

> ⚠️ **Pitfall:** the sandbox wildcard lets any branch of the org deploy. That is intended for a sandbox, and wrong for production.

The book hard-codes two GitHub thumbprints, and notes that a change there is the first thing to check if logins stop working.

> 👉 OIDC removes long-lived keys from GitHub. The trust policy is then the only gate, so review it like code.

<br>

---

<br>

<a id="s4"></a>
## 4. Audit trail and access logs

**CloudTrail** records API activity. The construct:

- writes to an encrypted S3 bucket with a 60-day move to cheaper storage
- sends logs to CloudWatch Logs for four months
- turns on file validation, multi-region logging, and all management, S3 and Lambda data events
- grants the KMS key to the CloudTrail service, limited by `aws:SourceArn`

**Access logs** need a bucket that S3 and the ELB service can write to. The bucket uses `LOG_DELIVERY_WRITE` and two bucket policy statements, one per service.

> ⚠️ **Pitfall:** `ELB_ACCOUNT_US_EAST_1` in the practice is a region-specific AWS service account. Other regions use other IDs.

> 👉 Keep logs in their own bucket, with public access blocked, so nothing else can tamper with them.

<br>

---

<br>

<a id="s5"></a>
## 5. VPC and subnet plan

The book plans IP space first, then builds the VPC from the plan.

| Environment | IP range | Note |
|-------------|----------|------|
| Higher (production) | `10.16.0.0/16` → `10.79.0.0/16` | room for more prod VPCs |
| Lower (staging, sandbox) | `10.80.0.0/16` → `10.143.0.0/16` | |
| Management | `10.144.0.0/16` → `10.159.0.0/16` | |

| Stage | AZs | NAT gateways |
|-------|-----|--------------|
| Production | 3 | 3 in real life (the book uses 1) |
| Staging | 2 | 1 in real life (the book uses 0) |

Each AZ gets four subnet types:

| Subnet | Netmask | Addresses | Route |
|--------|---------|-----------|-------|
| Public | `/21` | 2,048 | internet |
| Private | `/19` | 8,192 | NAT |
| Isolated | `/22` | 1,024 | none |
| VPN | `/27` | 32 | NAT (VPN clients) |

```python
ec2.SubnetConfiguration(name="PrivateSubnet",
    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS, cidr_mask=19)
```

> ⚠️ **Pitfall:** the VPC cannot be replaced without replacing what runs in it. Choose the CIDR before anything is deployed. The book also avoids `10.0.0.0` because a colleague's home LAN clashed with it.

> ⚠️ **Pitfall (verified):** the book's staging uses `nat_gateways=0` with private-egress subnets. CDK **accepts** this without an error. The synthesized staging template has **no NAT gateway**, so those private subnets have no route to the internet.

<br>

---

<br>

<a id="s6"></a>
## 6. Alarms: topics that fan out

Services publish to one SNS topic per team. Subscribers are added to the topic, not to each service.

```mermaid
flowchart LR
    S1[Service A] --> T[Platform topic]
    S2[Service B] --> T
    T --> E1[Email]
    T --> E2[Pager or Slack later]
```

`B1AlarmGroup` creates the topic and adds email subscribers only when `subscription_enabled` is true. So:

- **every** stage has the topic, so alarms never fail to find one
- only **production and management** send mail

The billing alarm is `B1BillingAlarm`: it watches `EstimatedCharges` (USD) and notifies the platform topic at **$200**.

> ✅ **Better:** the book manages billing thresholds in the console, because they change often. Keep only a high safety alarm in code.

> 👉 Services never need to know who is listening. They publish, and the topic does the rest.

<br>

---

<br>

<a id="s7"></a>
## 7. Example: build, test, synth

**What was built** ([`practice/09-platform-stack`](practice/09-platform-stack)):

| File | Role |
|------|------|
| `infra/stack.py` | `PlatformStack` |
| `infra/constructs/b2/*.py` | KMS, OIDC, CloudTrail, access logs, network, alarms |
| `infra/constructs/b1/*.py` | alarm group and billing alarm |
| `infra/constants.py` | placeholders (see changes) |
| `app.py` | staging and production stacks |
| `tests/test_platform.py` | 9 tests |

**Changes from the book:**

| Book | Practice | Why |
|------|----------|-----|
| GitHub org `Real-Life-IaC` | `your-org` | placeholder; set it to your org |
| real-looking alarm e-mails | `aws+…@example.com` | placeholders |
| account IDs | `222…`, `333…` | placeholders |
| AZ lookup (implicit) | committed `cdk.context.json` | synth works offline |
| `enforce_ssl=False` on CloudTrail | kept, with a comment | the book's value; set `True` in your own project |

**Test results** (9 pass):

| Test | Checks |
|------|--------|
| `test_stage_name_is_exported_to_ssm` | `/platform/stage` = `staging` |
| `test_kms_key_has_rotation_enabled` | `EnableKeyRotation: true` |
| `test_sandbox_oidc_trusts_any_branch_others_do_not` | wildcard only in sandbox |
| `test_cloudtrail_is_multi_region_with_validation` | multi-region and file validation |
| `test_access_logs_bucket_blocks_public_access` | all four public-access blocks |
| `test_vpc_uses_the_cidr_and_eight_subnets_for_two_azs` | 8 subnets for 2 AZs |
| `test_alarm_topics_exist_everywhere_but_subscribe_only_in_production` | 0 vs 2 subscriptions |
| `test_billing_alarm_threshold_is_200_usd` | threshold 200 |
| `test_cidr_too_small_for_subnet_plan_is_rejected` | error text (section 8) |

**Real CLI results:**

```
cdk synth              rc=0 (both stages)
cfn-lint staging       rc=4 (warnings: W3005 x2, W3045 x1)
cfn-lint production    rc=4 (same warnings)
```

Exit code 4 in cfn-lint means **warnings only**, with no errors. The warnings are about a dependency the template already enforces, and the legacy `AccessControl` property.

<br>

---

<br>

<a id="s8"></a>
## 8. Error path: a CIDR too small for the plan

I passed `10.80.0.0/24` instead of `/16`. The public subnet needs a `/21`, which cannot fit.

```
1 of /21 exceeds remaining space of 10.80.0.0/24
```

The test `test_cidr_too_small_for_subnet_plan_is_rejected` matches this text. The error comes from **synth**, before any AWS call.

> ⚠️ **Pitfall:** the error names the subnet size, not the stack. Read it against the subnet table in section 5.

<br>

---

<br>

<a id="s9"></a>
## 9. What was not run

| Not run | Why |
|---------|-----|
| `cdk deploy` (both stages) | creates billable VPC, NAT and CloudTrail resources |
| OIDC login from GitHub | needs a real repo and account |
| Email subscription confirmation | needs real mailboxes |
| The book's manual SSM reads from another app | that app is built in later chapters |

<br>

---

<a id="say-this"></a>

## 🎯 Interview lines ("Say this")

**What is a platform stack?**
One stack per account with the shared basics: a KMS key, audit trail, network, alarms and deploy trust.

**Why use OIDC for CI/CD?**
Workflows get short-lived credentials, so there are no long-lived access keys to leak.

**Why plan IP ranges before building a VPC?**
A VPC's CIDR cannot change without replacing everything in it, and ranges can clash with office networks.

**Why SNS topics for alarms?**
Services publish to a topic, and subscribers change without touching the services.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
STACK PARTS
SSM /platform/stage          stage name for other apps
KMS default key              rotation on, ARN and ID in SSM
GitHub OIDC                  sub claim decides who can deploy
CloudTrail                   multi-region, validated, 4-month logs
Access logs bucket           S3 + ELB write policies
VPC                          /16 per account, four subnet types

IP PLAN
prod 10.16.0.0/16   lower 10.80.0.0/16   mgmt 10.144.0.0/16
subnets: public /21, private /19, isolated /22, vpn /27

ALARMS
B1AlarmGroup                 topic always; email only in prod
B1BillingAlarm               EstimatedCharges >= 200 USD

GOTCHAS
nat_gateways=0 + private egress: accepted, no NAT route
CIDR too small: "1 of /21 exceeds remaining space"
ELB account ID is region-specific

NOT RUN
deploy, OIDC login, email confirmation
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
