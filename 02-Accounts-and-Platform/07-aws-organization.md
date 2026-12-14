<a id="top"></a>

# 🏢 07 - Creating the AWS Organization

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 7, book pages 67–73. Code repo: <https://github.com/Real-Life-IaC/ch-orgs-sso>
> **Contents in the book:** 7.1 Accounts with AWS Organizations (7.1.1 our own L2 constructs · 7.1.2 defining the organization) · 7.2 Deploying the stack
> **Status:** chapter read in full. Practice in [`practice/07-aws-organization`](practice/07-aws-organization): **5 tests pass**, the app **synthesizes with the CDK CLI**, and the template **passes cfn-lint**. **Not run:** deploy. A deploy **creates real AWS accounts**, so I did not run it.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why one organization, many accounts](#s1) | Lesson |
| 2 | [The L1 constructs and why I wrap them](#s2) | Lesson |
| 3 | [Defining the organization](#s3) | Lesson |
| 4 | [Example: build, test, synth](#s4) | Example |
| 5 | [Error path: the same account name twice](#s5) | Example |
| 6 | [Deploying: what it creates](#s6) | Lesson |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. Why one organization, many accounts

> **AWS Organizations** = a tree of accounts under one **management account**. Organizational Units (OUs) group accounts, and policies and billing apply at each level.

The book uses four accounts:

| Account | OU | Purpose |
|---------|----|---------|
| Management | (root) | billing, Identity Center, organization admin |
| Production | `HigherEnv` | live workloads |
| Staging | `LowerEnv` | QA |
| Sandbox | `LowerEnv` | development and testing |

Separate accounts give **blast-radius isolation**: a mistake in sandbox cannot touch production.

<br>

---

<br>

<a id="s2"></a>
## 2. The L1 constructs and why I wrap them

There is **no L2 construct** for Organizations yet, so you start from three L1 constructs:

| L1 construct | Creates |
|--------------|---------|
| `CfnOrganization` | the organization (the account that runs it becomes the management account) |
| `CfnOrganizationalUnit` | an OU under the root or another OU |
| `CfnAccount` | a member account |

The book wraps each one in an **L2** class (`infra/constructs/l2/orgs.py`):

```python
class L2Account(orgs.CfnAccount):
    def __init__(self, scope, id, name, email, parent):
        super().__init__(scope=scope, id=id, account_name=name,
                         email=email, parent_ids=[parent._id])
        self.account_id = self.attr_account_id   # friendly property
```

| Wrapper gives | Example |
|---------------|---------|
| typed arguments | `parent: L2OrganizationalUnit \| L2Organization` |
| friendly properties | `account_id`, `organizational_unit_id` |
| helper methods | `org.add_organizational_unit(name=...)`, `ou.add_account(name=..., email=...)` |

> 📝 **Note:** check the CDK docs for an L2 before you copy this pattern. The book says to do so.

<br>

---

<br>

<a id="s3"></a>
## 3. Defining the organization

`B2Organization` builds the whole tree with helper calls:

```python
self.organization = L2Organization(scope=self, id="Organization", feature_set=FeatureSet.ALL)

higher_env_ou = self.organization.add_organizational_unit(name="HigherEnv")
lower_env_ou  = self.organization.add_organizational_unit(name="LowerEnv")

self.prod_account    = higher_env_ou.add_account(name="Production", email="...")
self.sandbox_account = lower_env_ou.add_account(name="Sandbox", email="...")
self.staging_account = lower_env_ou.add_account(name="Staging", email="...")
```

> ⚠️ **Warning:** each account needs its **own** email address. Use a group or alias mailbox (for example `aws+production@…`), so the mail survives if the person who set it up leaves.

Passwords are **not** in the code. You set them through "Forgot password" on each account's email, then turn on MFA, as Appendix A describes.

<br>

---

<br>

<a id="s4"></a>
## 4. Example: build, test, synth

**What I built** ([`practice/07-aws-organization`](practice/07-aws-organization)):

| File | Role |
|------|------|
| `infra/constructs/l2/orgs.py` | `L2Account`, `L2OrganizationalUnit`, `L2Organization`, and `FeatureSet` |
| `infra/constructs/b2/organization.py` | `B2Organization`: OUs and three accounts |
| `infra/stack.py` | `OrgsStack` |
| `tests/test_organization.py` | 5 tests |

**Changes from the book:**

| Book | Practice | Why |
|------|----------|-----|
| real-looking emails on `real-life-iac.com` | `aws+production@example.com` etc. | placeholders, not a real domain |
| `FeatureSet` used but not shown | a small `StrEnum` in `orgs.py` | so the code runs on its own |

**Run:**

```bash
pip install -r requirements.txt
python -m pytest             # expect 5 passed
cdk synth                    # writes cdk.out/
```

**Test results** (5 pass):

| Test | Checks |
|------|--------|
| `test_one_organization_with_all_features` | one `Organization`, `FeatureSet: ALL` |
| `test_two_organizational_units` | `HigherEnv` and `LowerEnv` |
| `test_three_accounts_with_expected_names` | `Production`, `Sandbox`, `Staging` |
| `test_every_account_is_placed_under_an_ou` | each account has exactly one `ParentIds` entry |
| `test_duplicate_account_name_is_rejected` | same name twice fails at synth |

**Real CLI synth + cfn-lint:**

```
AWS::Organizations::Organization        1
AWS::Organizations::OrganizationalUnit  2
AWS::Organizations::Account             3
cfn-lint                                rc=0 (no findings)
```

<br>

---

<br>

<a id="s5"></a>
## 5. Error path: the same account name twice

`add_account` stores accounts by name, and each account's CDK id is its name. A second `Sandbox` clashes with the first:

```
RuntimeError: There is already a Construct with name 'Sandbox' in Stack2 [Dup]
```

The test `test_duplicate_account_name_is_rejected` checks this exact message. It fails **at synth**, before any AWS call, which is the cheapest place to catch it.

> 💡 **Tip:** if you ever need two accounts with similar names, give each a distinct `name`, because the name is also the CDK id.

<br>

---

<br>

<a id="s6"></a>
## 6. Deploying: what it creates

The book deploys by hand until chapter 12 adds CI/CD:

```bash
aws sso login
cdk deploy --profile management_admin
```

What a deploy does, in plain terms:

| Step | Result | Note |
|------|--------|------|
| `CfnOrganization` | creates the organization | runs in the management account |
| 2 × `CfnOrganizationalUnit` | creates the OUs | free |
| 3 × `CfnAccount` | **creates three real AWS accounts** | not verified here what a later stack delete does to them; check the AWS docs first |

> ⚠️ **Warning:** treat account creation as **permanent**. The book does not say what `cdk destroy` does to the accounts, and I did not test it. Check the docs and test with `cdk synth` and the tests before you deploy.

**Not run:** the deploy, the email and password setup, and MFA on the new accounts. Each needs a real account and mailboxes.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
L1 CONSTRUCTS
CfnOrganization            the organization (run in management account)
CfnOrganizationalUnit      OU under root or another OU
CfnAccount                 member account (creates a real account on deploy)

L2 WRAPPERS (book)
L2Organization.add_organizational_unit(name=...)
L2OrganizationalUnit.add_account(name=..., email=...)
L2Organization.add_account(name=..., email=...)

RULES
one unique email per account (use aliases)
construct id = name, so names must be unique in a stack
check for an L2 in the CDK docs first

TESTS (synth only)
find_resources("AWS::Organizations::Account")
duplicate names -> RuntimeError at synth

DEPLOY (not run here)
aws sso login ; cdk deploy --profile management_admin
accounts created on deploy are permanent
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
