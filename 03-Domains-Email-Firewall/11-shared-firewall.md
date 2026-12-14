<a id="top"></a>

# 🛡️ 11 - Shared CloudFront Firewall

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 11, book pages 137–143. Code repo: <https://github.com/Real-Life-IaC/ch-firewall>
> **Priority:** medium. Needed before the frontend goes public (chapter 13).
> **Status:** chapter read in full. Practice in [`practice/11-shared-firewall`](practice/11-shared-firewall): **5 tests pass**, the stack **synthesizes**, and cfn-lint **passes**. **Not run:** deploy, and attaching the ACL to a CloudFront distribution.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why a firewall, and why one shared](#s1) | Lesson |
| 2 | [The rules](#s2) | Lesson |
| 3 | [No L2 construct: wrapping the L1](#s3) | Lesson |
| 4 | [Region and scope](#s4) | Lesson |
| 5 | [Example: build, test, synth](#s5) | Example |
| 6 | [Error path: an invalid default action](#s6) | Example |
| 7 | [What was not run](#s7) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why a firewall, and why one shared

> **AWS WAF** = Web Application Firewall. It inspects each request and allows, blocks or counts it.
> **Web ACL** = the list of rules that WAF applies. You attach one ACL to a resource.

WAF attaches to CloudFront, API Gateway and AppSync. The book puts **one** ACL in front of every CloudFront distribution, because the React micro-frontends share the same rules.

```mermaid
flowchart LR
    U[Users] --> W[Shared Web ACL]
    W --> F1[Frontend A distribution]
    W --> F2[Frontend B distribution]
```

> 👉 One ACL per rule set, not one per distribution. A rule change then applies everywhere at once.

<br>

---

<br>

<a id="s2"></a>
## 2. The rules

| Priority | Rule | What it does |
|----------|------|--------------|
| 0 | **Throttle** (custom) | blocks an IP above **2,000 requests per 5 minutes** |
| 1 | AWS IP reputation list | blocks IPs that AWS threat intelligence flags as bots or threats |
| 2 | AWS common rule set | covers many OWASP Top 10 patterns |
| 3 | AWS known bad inputs | blocks request patterns known to exploit bugs |
| 4 | AWS SQL injection | blocks SQL injection patterns |

The default action is **allow**: anything no rule blocks gets through. Priorities run from lowest to highest.

> ⚠️ **Pitfall:** the book's rules are a baseline, not a full defence. The book says to review them against the shared responsibility model, and to get security advice.

> 👉 Managed rule groups give good coverage for free. Your own rules cover what is specific to your app.

<br>

---

<br>

<a id="s3"></a>
## 3. No L2 construct: wrapping the L1

There is no L2 for WAF, so the book wraps `CfnWebACL` (L1) in its own classes:

| Class | Wraps | Gives you |
|-------|-------|-----------|
| `WebAclAwsRule` | `RuleProperty` | one managed rule group by enum name |
| `ThrottleStatement` | `StatementProperty` | the rate-based rule |
| `WebAclCustomRule` | `RuleProperty` | a block rule from any statement |
| `WebAcl` | `CfnWebACL` | scope and default action as enums |

```python
class WebAcl(wafv2.CfnWebACL):
    def __init__(self, scope, id, metric_name, web_acl_scope, default_action, rules):
        super().__init__(
            scope_=scope,                  # the CONSTRUCT scope
            id=id,
            default_action={default_action: {}},
            scope=web_acl_scope,           # the WAF scope: CLOUDFRONT
            visibility_config={...},
            rules=rules,
        )
```

> ⚠️ **Pitfall:** the first keyword is `scope_` and the WAF scope is `scope`. The names look swapped. `scope_` is the construct scope, and `scope` is CLOUDFRONT or REGIONAL. I checked the signature to be sure.

The book notes that the L2 set is growing. Check the CDK docs for a native L2 before copying this.

> 👉 Wrap an L1 only as far as you need it. The book leaves out most WAF features on purpose.

<br>

---

<br>

<a id="s4"></a>
## 4. Region and scope

| Scope | Attaches to | Region |
|-------|-------------|--------|
| `CLOUDFRONT` | CloudFront distributions | **must be `us-east-1`** |
| `REGIONAL` | API Gateway, ALB, AppSync | the app's region |

The stack therefore pins `us-east-1`. The practice's `app.py` says so in a comment.

**Cost choice from the book:** deploy the firewall **only in production**. Lower environments sit behind a VPN, so there is less risk. The downside is that you cannot test WAF rules outside production.

> 👉 CloudFront WAF lives in `us-east-1` whatever your app's region is. Put it in its own stack so the region is explicit.

<br>

---

<br>

<a id="s5"></a>
## 5. Example: build, test, synth

**What was built** ([`practice/11-shared-firewall`](practice/11-shared-firewall)):

| File | Role |
|------|------|
| `infra/constructs/l2/waf.py` | enums, managed rule, rate rule, custom rule, `WebAcl` |
| `infra/constructs/b2/firewall.py` | the ACL with five rules, plus an SSM export of its ARN |
| `infra/stack.py`, `app.py` | `FirewallStack` in `us-east-1`, production account placeholder |
| `tests/test_firewall.py` | 5 tests |

**Changes from the book:**

| Book | Practice | Why |
|------|----------|-----|
| ARN export not shown | SSM `/platform/firewall/cloudfront/web-acl/arn` | the book says it exports; this shows how |
| no account | placeholder account `333…` | synth needs an account |

**Test results** (5 pass):

| Test | Checks |
|------|--------|
| `test_one_cloudfront_web_acl_with_allow_by_default` | scope `CLOUDFRONT`, default `Allow` |
| `test_five_rules_with_unique_priorities_0_to_4` | priorities 0 to 4 |
| `test_throttle_rule_limits_each_ip_to_2000_requests` | rate 2000, IP key, block |
| `test_four_aws_managed_rule_groups_are_used` | four exact managed rule names |
| `test_web_acl_arn_is_exported_to_ssm` | SSM parameter exists |

**Real CLI results:**

```
cdk synth      rc=0
cfn-lint       rc=0
```

<br>

---

<br>

<a id="s6"></a>
## 6. Error path: an invalid default action

I changed the default action to `"deny"`, which WAF does not accept (only `Allow` or `Block`).

| Check | Result |
|-------|--------|
| `cdk synth` | **rc=0** |
| `cfn-lint` | **rc=0** |
| Template `DefaultAction` | **`{}`** (empty) |

CDK builds `{"deny": {}}`, but the L1 construct **silently drops** the unknown key. The template is then invalid, and neither synth nor cfn-lint reports it. **AWS should reject it at deploy. I did not deploy, so that is unverified.**

> ⚠️ **Pitfall:** L1 constructs take plain dictionaries, and CDK does not check them. A `StrEnum` only helps your editor. Add a test that checks `DefaultAction` is `Allow` or `Block`, which the practice test `test_one_cloudfront_web_acl_with_allow_by_default` does for the current value.

<br>

---

<br>

<a id="s7"></a>
## 7. What was not run

| Not run | Why |
|---------|-----|
| `cdk deploy` | creates a billable WAF ACL and needs an account |
| Attaching the ACL to a distribution | comes with the frontend chapter (13) |
| Rule behaviour under real traffic | needs a live distribution |
| The `deny` deploy failure | needs a deploy (see section 6) |

<br>

---

<a id="say-this"></a>

## 🎯 Interview lines ("Say this")

**Why one WAF for several CloudFront distributions?**
The rules are the same, so one Web ACL gives one place to change them.

**Why is the WAF stack in us-east-1?**
CloudFront-scoped WAF resources must be created in us-east-1, whatever region the app uses.

**What does the throttle rule do?**
It blocks any IP that sends more than 2,000 requests in 5 minutes, which limits simple DDoS floods.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
RULES (priority)
0  Throttle: block IP above 2000 req / 5 min
1  AWS IP reputation list
2  AWS common rule set
3  AWS known bad inputs
4  AWS SQL injection
default: ALLOW

CFN WEB ACL (L1)
scope_  = construct scope        (first keyword)
scope   = CLOUDFRONT or REGIONAL (WAF scope)

REGION
CLOUDFRONT scope -> us-east-1 only

GOTCHAS
invalid default action -> DefaultAction becomes {} silently
synth and cfn-lint do not catch it; deploy would

NOT RUN
deploy, attach to distribution, live traffic
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
