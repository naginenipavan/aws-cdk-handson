<a id="top"></a>

# 🧾 A - Setting Up Your AWS Account

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), appendix A, book pages 324–332.
> **Priority:** medium. It is a one-time setup, and most of it is console steps.
> **Running example:** a management account with root secured, a federated admin user from Identity Center, and CDK bootstrapped.
> **Status:** read in full. **No practice folder:** the steps are console clicks, CLI commands and one bootstrap. They need a real AWS account, so **nothing was run**.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [A.1 Create the account and secure root](#s1) | Lesson |
| 2 | [A.2 Allow IAM access to billing](#s2) | Lesson |
| 3 | [A.3 Create a user in Identity Center](#s3) | Lesson |
| 4 | [A.3.2 Federated CLI access](#s4) | Lesson |
| 5 | [A.4 Bootstrap CDK](#s5) | Lesson |
| 6 | [A.5 to A.7 Domain, email and credits](#s6) | Lesson |
| 7 | [What was not run](#s7) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. A.1 Create the account and secure root

1. Sign up at the AWS site (top-right signup button).
2. Log in as **root**, open the account menu, choose **Security Credentials**, then **Assign MFA Device** under multi-factor authentication.

> 👉 Use root only for the few tasks that need it. Everything else goes through a federated user.

The book says account IDs and ARNs are identifying, not secret. Security comes from access controls and policies, not from hiding IDs. That is why the book shows its own, and why this note does not.

<br>

---

<br>

<a id="s2"></a>
## 2. A.2 Allow IAM access to billing

Billing is root-only by default. In the management account, open the billing settings and turn on **IAM user and role access to Billing information**. IAM users with the right policy can then read billing data.

<br>

---

<br>

<a id="s3"></a>
## 3. A.3 Create a user in Identity Center

Use **AWS Identity Center** for human users. The book creates one admin user for itself now and replaces it with CDK-built permissions in chapter 8.

1. Create the user. The book uses the **email address as the username**.
2. Under **Multi-account permissions → Permission sets**, create a set with the `AdministratorAccess` policy.
3. In the **AWS accounts** tab, assign the user and that set to the accounts.
4. Accept the invitation email, set up MFA, and log in to the access portal.

> ⚠️ **Pitfall:** the access-portal URL is the book's own. Change it under Identity Center **Settings**, and use your own URL in the CLI config.

<br>

---

<br>

<a id="s4"></a>
## 4. A.3.2 Federated CLI access

Federated users get **temporary credentials** from an identity provider. The book says this is safer than long-lived access keys, because a stolen or compromised laptop exposes only short-lived credentials. Use AWS CLI v2.

The book stores no credentials in `~/.aws/config`. The layout with placeholders:

```ini
[default]
sso_start_url = https://<your-portal>.awsapps.com/start
sso_region = us-east-1
region = us-east-1

[profile management_admin]
sso_account_id = <management-account-id>
sso_start_url = https://<your-portal>.awsapps.com/start
sso_region = us-east-1
sso_role_name = AdministratorAccess
region = us-east-1
```

```bash
aws sso login                                            # browser, then MFA
aws sts get-caller-identity --profile management_admin   # check which account you are in
```

The book notes you do not need `aws sso login` again to switch between accounts in the same session.

<br>

---

<br>

<a id="s5"></a>
## 5. A.4 Bootstrap CDK

Bootstrap prepares an account and region for CDK: roles, configuration and the environment CDK deploys into. The book creates a custom deployment policy first, then bootstraps with it. Its file is `bootstrap/bootstrap_policy.json`, from its repository (section 4.1.1 of the book):

```bash
aws iam create-policy \
  --policy-name CdkDeploymentPolicy \
  --policy-document file://bootstrap/bootstrap_policy.json \
  --profile management_admin

cdk bootstrap aws://<account-id>/us-east-1 \
  --cloudformation-execution-policies arn:aws:iam::<account-id>:policy/CdkDeploymentPolicy \
  --profile management_admin
```

Replace the account ID and region with your own. Bootstrap is per account and region.

<br>

---

<br>

<a id="s6"></a>
## 6. A.5 to A.7 Domain, email and credits

- **A.5 Domain:** register the domain in Route 53 from the management account, and enable **transfer lock** so it cannot move to another registrar.
- **A.6 Email:** the book sets up email with **Google Workspace**, adding its MX records to the hosted zone.
- **A.7 Credits:** the book applied for AWS Rapid Ramp Credits. It took about a week to approve and gave $300. This is optional.

<br>

---

<br>

<a id="s7"></a>
## 7. What was not run

- **Nothing in this appendix was run.** It needs an AWS account, a domain and a mailbox.
- **No practice code.** The CLI config and bootstrap commands are reference only, with placeholders.
- **Not checked:** the contents of `bootstrap/bootstrap_policy.json`. It is in the book's repository, not in the appendix text.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**Why use Identity Center instead of IAM users with access keys?**
Humans get temporary credentials through a federated login, so a stolen laptop exposes only short-lived credentials.

**What does `cdk bootstrap` set up?**
The environment CDK needs to deploy into that account and region, including the roles and the asset storage.

**Why secure root and stop using it?**
Root has full control of the account. Day-to-day work should use a federated admin with MFA.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
ROOT
signin, then Security Credentials -> Assign MFA Device
use root only for account-level tasks

BILLING
enable "IAM user and role access to Billing information"

IDENTITY CENTER
user = email; permission set = AdministratorAccess (replaced in ch 8)
assign the user and set in the AWS accounts tab

CLI
AWS CLI v2; no keys in ~/.aws/config
aws sso login
--profile <name>; aws sts get-caller-identity to check

BOOTSTRAP
create CdkDeploymentPolicy, then cdk bootstrap aws://<acct>/<region>

DOMAIN AND EMAIL
Route 53 registration with transfer lock; Google Workspace MX records

NOT RUN
everything (needs an account)
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
