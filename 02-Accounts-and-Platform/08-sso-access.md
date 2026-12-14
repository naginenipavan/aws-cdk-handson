<a id="top"></a>

# 🔐 08 - Configuring SSO Access

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 8, book pages 74–90. Code repo: <https://github.com/Real-Life-IaC/ch-orgs-sso>
> **Contents in the book:** 8.1 IAM Identity Center · 8.2 SSO groups · 8.3 Extending `aws_sso` (constants, objects, `PermissionSet`, `Assignment`) · 8.4 Permission sets · 8.5 Assignments · 8.6 The stack · 8.7 Using the permissions
> **Status:** chapter read in full. Practice in [`practice/08-sso-access`](practice/08-sso-access): **5 tests pass**, the app **synthesizes**, and the template **passes cfn-lint**. **Not run:** deploy, groups and users in the console, and `aws sso login`. All account, instance and group IDs are **placeholders**.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Identity Center in five words](#s1) | Lesson |
| 2 | [Groups are created by hand](#s2) | Lesson |
| 3 | [The `aws_sso` wrappers](#s3) | Lesson |
| 4 | [Permission sets and assignments](#s4) | Lesson |
| 5 | [Example: build, test, synth](#s5) | Example |
| 6 | [Error path: a bad session duration](#s6) | Example |
| 7 | [Using it: profiles and deploy](#s7) | Lesson |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. Identity Center in five words

> **IAM Identity Center** = one place where people sign in, and then assume roles in many accounts. No IAM users per account.

| Term | Meaning |
|------|---------|
| **Principal** | a user or a **group** |
| **Target** | an AWS account |
| **PermissionSet** | the policies a principal gets when it assumes a role in a target |
| **Assignment** | links one principal + one permission set + one target |
| **SsoInstance** | the Identity Center instance (one per organization) |

The **assignment** is the centre of the model: it says who gets what, where.

> 📝 **Note:** the book's reason for SSO is practical. It is safer than IAM users with cross-account roles, and engineers get a better console experience.

<br>

---

<br>

<a id="s2"></a>
## 2. Groups are created by hand

CloudFormation and CDK **cannot create** Identity Center users or groups. You create the groups in the console and copy their IDs into code. Only the IDs and the instance ARN are needed.

| Group | Used for |
|-------|----------|
| `Administrators` | full console access |
| `Engineers` | restricted access (read-only, plus power user in sandbox) |
| `Finance` | billing console only |
| `VPN` | VPN access (chapter 15) |

> 💡 **Tip:** if you use an external identity provider (Okta, Azure AD), the groups come from there and this chapter's code still applies.

<br>

---

<br>

<a id="s3"></a>
## 3. The `aws_sso` wrappers

There is no L2 for `aws_sso`, so the book adds one on top of the L1 `CfnPermissionSet` and `CfnAssignment`.

| Layer | Contents |
|-------|----------|
| **Constants** (`StrEnum`) | `SessionDuration` (`PT1H` … `PT24H`), `PrincipalType`, `TargetType` |
| **Plain objects** | `UserPrincipal`, `GroupPrincipal`, `AccountTarget`, `SsoInstance` (no Cfn resource exists for them) |
| **L2 `PermissionSet`** | wraps `CfnPermissionSet`; adds `create_assignment(principal, targets)` |
| **L2 `Assignment`** | wraps `CfnAssignment` with one principal, one permission set and one target |

```python
class SessionDuration(StrEnum):
    ONE_HOUR = "PT1H"
    EIGHT_HOURS = "PT8H"
    # ...
```

> ⚠️ **Warning:** a `StrEnum` gives you **type hints and autocomplete**. It does **not** validate the value at synth time. A string like `"PT99H"` passes (see section 6).

<br>

---

<br>

<a id="s4"></a>
## 4. Permission sets and assignments

The book defines generic permission sets, then assigns them to groups in accounts:

| Permission set | Managed policy | Session | Assigned to |
|----------------|---------------|---------|-------------|
| `Administrator` | `AdministratorAccess` | 1 hour | Administrators → all four accounts (incl. management) |
| `PowerUser` | `PowerUserAccess` | 8 hours | Engineers → sandbox only |
| `ReadOnly` | `ReadOnlyAccess`, `AWSBillingReadOnlyAccess`, `CloudWatchLogsReadOnlyAccess` + inline `lambda:InvokeFunction` | 8 hours | Engineers → production, staging, sandbox |
| `Billing` | `job-function/Billing` | 8 hours | Finance → management only |

That is **4 permission sets** and **9 assignments** (3 + 1 + 4 + 1).

> 📝 **Note:** the book shows `B1AdministratorAccess` and `B1ReadOnlyAccess`, but not `PowerUser` or `Billing`. I wrote those two using the managed policies named in the book's text.

> 💡 **Tip:** an inline policy on `ReadOnly` adds a permission for one group everywhere, without a new permission set. The book uses it to let engineers invoke Lambda functions.

**Review by pull request.** An engineer who needs more access opens a PR that edits these lists. The platform team reviews it. Everyone can read who has what.

<br>

---

<br>

<a id="s5"></a>
## 5. Example: build, test, synth

**What I built** ([`practice/08-sso-access`](practice/08-sso-access)):

| File | Role |
|------|------|
| `infra/constants.py` | account IDs, instance ARN and group IDs (**placeholders**) |
| `infra/constructs/l2/sso.py` | constants, objects, `PermissionSet`, `Assignment` |
| `infra/constructs/b1/sso.py` | the four permission sets |
| `infra/constructs/b2/sso_assignments.py` | the nine assignments |
| `infra/stack.py` | `SsoStack` with the owner/repo/stack tags |
| `app.py` | deploys to the management account (`us-east-1`) |

**Changes from the book:**

| Book | Practice | Why |
|------|----------|-----|
| account targets read from the `B2Organization` object | account IDs from `constants.py` | the folder runs on its own, without chapter 7 |
| real-looking account, instance and group IDs | placeholders (`111111111111`, `ssoins-0000…`, `00000000-…`) | do not publish real IDs |
| `B1PowerUserAccess`, `B1BillingAccess` not shown | written from the managed policy names in the text | so the code is complete |

**Run:**

```bash
pip install -r requirements.txt
python -m pytest           # expect 5 passed
cdk synth                  # writes cdk.out/
```

**Test results** (5 pass):

| Test | Checks |
|------|--------|
| `test_four_permission_sets` | four `AWS::SSO::PermissionSet` |
| `test_nine_assignments` | nine `AWS::SSO::Assignment` |
| `test_only_administrators_and_billing_touch_management` | two assignments target the management account |
| `test_power_user_is_only_in_sandbox` | engineers' PowerUser assignment targets sandbox only |
| `test_read_only_has_the_lambda_inline_policy` | the ReadOnly permission set has `lambda:InvokeFunction` |

The inline policy passes straight into the L1 construct (`iam.PolicyDocument`), so no manual JSON is needed.

**Real CLI synth and cfn-lint:** `SsoManagement` synthesizes (exit 0) and the template passes `cfn-lint` (exit 0).

<br>

---

<br>

<a id="s6"></a>
## 6. Error path: a bad session duration

I changed one session value in a scratch copy from `ONE_HOUR` to the string `"PT99H"` (not a valid duration) and ran the same checks:

| Check | Result |
|-------|--------|
| `cdk synth` | **exit 0**: nothing validates the value |
| `cfn-lint` on the template | **exit 0**: no finding |

The bad value survives both checks. It would reach AWS, which should reject it at deploy. **I did not verify that**, because I did not deploy.

> ⚠️ **Warning:** the enum is only for typing. To catch a bad value early, add a unit test that checks the value is in `SessionDuration`, or build the value only from the enum. Do not rely on the synth step.

<br>

---

<br>

<a id="s7"></a>
## 7. Using it: profiles and deploy

**Deploy** (manual until CI/CD in chapter 12; **not run here**):

```bash
aws sso login
cdk deploy SsoManagement --profile management_admin
```

The book also says to **delete** the `AdministratorAccess` permission set created by hand in Appendix A. This code manages it from now on.

**Engineers use profiles** in `~/.aws/config` (the book keeps templates in an `aws_profiles/` folder):

```ini
[profile sandbox]
sso_account_id = 444444444444
sso_start_url  = https://example.awsapps.com/start
sso_region     = us-east-1
sso_role_name  = ReadOnly
```

Then:

```bash
aws sso login
aws s3 ls --profile sandbox
```

> 📝 **Note:** `sso_role_name` must match a permission set name. If you rename one in code, every profile that uses it breaks.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
CONCEPTS
Principal    user or GROUP
Target       AWS account
PermissionSet  policies a principal assumes
Assignment   principal + permission set + target

CANNOT BE CODED (CDK/Cfn)
users and groups: create in the console, copy IDs

WRAPPERS (book)
PermissionSet(scope, id, sso_instance, managed_policies, inline_policy, session_duration)
  .create_assignment(principal=GroupPrincipal(id), targets=[AccountTarget(acct)])

PERMISSION SETS (this example)
Administrator  AdministratorAccess      1h
PowerUser      PowerUserAccess          8h   (sandbox)
ReadOnly       ReadOnlyAccess + inline  8h
Billing        job-function/Billing     8h   (management)

TESTS
find_resources("AWS::SSO::Assignment") -> 9
enum values are type hints only: no validation

PROFILES
sso_role_name = permission set name
aws sso login ; aws s3 ls --profile sandbox
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
