<a id="top"></a>

# 🌐 10 - Configuring Domain Names and Emails

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 10, book pages 118–135. Code repo: <https://github.com/Real-Life-IaC/ch-domain-email>
> **Priority:** high. Users need names, and apps need to send mail from your domain.
> **Status:** chapter read in full. Practice in [`practice/10-domains-and-email`](practice/10-domains-and-email): **9 tests pass**, three stacks **synthesize**, and cfn-lint **passes** on all three. **Not run:** deploy, and every manual DNS and SES step. Those need a real domain and console access. I used the reserved domain `example.com` in the practice.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why names and mail need their own stack](#s1) | Lesson |
| 2 | [Public and private hosted zones](#s2) | Lesson |
| 3 | [Certificates: two ways to validate](#s3) | Lesson |
| 4 | [Manual steps you cannot skip](#s4) | Lesson |
| 5 | [SES: sending mail from your domain](#s5) | Lesson |
| 6 | [Book bug: the SMTP user ID](#s6) | Lesson |
| 7 | [Example: build, test, synth](#s7) | Example |
| 8 | [Error path: a duplicate username](#s8) | Example |
| 9 | [What was not run](#s9) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why names and mail need their own stack

> **Route 53** = AWS DNS. A **hosted zone** = the set of DNS records for one domain.
> **SES** = Simple Email Service. It sends mail for your domain, and for SMTP logins from other services.

The book keeps this stack apart from the platform stack (chapter 9) to keep each stack small. It also skips the management account: it has no private zone.

> 👉 Split a stack when its parts change on a different schedule. DNS and mail change far less often than app stacks.

<br>

---

<br>

<a id="s2"></a>
## 2. Public and private hosted zones

```mermaid
flowchart TD
    P[Public zone: example.com - production only]
    P --> A[api.example.com - anyone on the internet]
    V[Private zone: staging.example.com - VPC only]
    V --> D[airflow.staging.example.com - VPN users]
```

| Zone | Where | Holds |
|------|-------|-------|
| Public `example.com` | production account only | records that the internet resolves |
| Private `<stage>.example.com` | one per stage, attached to the VPC | internal services |

Creating the public zone only in production is a **choice**, controlled by a flag in `app.py`.

> ✅ **Better:** two small constructs (`B1PublicHostedZone`, `B1PrivateHostedZone`) instead of one with `if` statements. The book admits this repeats code, and says the extra clarity is worth it.

> 👉 Public for the internet, private for the VPC. Same domain, different audience.

<br>

---

<br>

<a id="s3"></a>
## 3. Certificates: two ways to validate

> **ACM** = AWS Certificate Manager. It issues the TLS certificates for your names.

| Zone | Validation | Why |
|------|------------|-----|
| Public | **DNS**: CDK adds the CNAME record to the public zone | the zone is public, so ACM can check it |
| Private | **Email**: a link is sent to `admin@<domain>` | ACM cannot see records in a private zone |

```python
acm.Certificate(
    scope=self, id="Certificate",
    domain_name=zone_name,
    subject_alternative_names=[f"*.{zone_name}"],
    validation=acm.CertificateValidation.from_email(),   # private zone
)
```

The private zone gets its **own** certificate, not the public one. That keeps sharing simple across accounts: each account imports its own certificate by ARN.

> ⚠️ **Pitfall:** email validation sends mail to `admin@<domain>`. Check that address receives mail before you deploy, or the stack waits forever.

<br>

---

<br>

<a id="s4"></a>
## 4. Manual steps you cannot skip

The book automates most of this stack, but three steps stay manual. Document them in the repo.

```mermaid
flowchart LR
    D[Deploy stack] --> E[Approve certificate e-mail]
    E --> N[Copy NS records to registrar]
    N --> S[Add NS records for each private zone]
```

| Step | Where | When |
|------|-------|------|
| Approve the private-zone certificate e-mail | your mailbox | during each deploy |
| Replace the registrar's nameservers with the production zone's NS records | management console | once, for the production domain |
| Add an NS record in the public zone for each private subdomain | production console | for each new private zone |

> ⚠️ **Pitfall:** the production deploy can hang even after the private certificate is approved. The public zone's DNS validation waits until the nameservers change. Plan for it.

> 👉 Automating a one-time job costs more than it saves. Write the steps in a README.

<br>

---

<br>

<a id="s5"></a>
## 5. SES: sending mail from your domain

Two uses, as the book describes them:

| Use | How |
|-----|-----|
| Internal transactional mail (order confirmations) | email identities send from `support@<domain>` |
| Third-party SMTP (for example, Auth0 verification mail) | an IAM user with `ses:SendRawEmail` gets an SMTP key pair |

The construct builds these in order:

```mermaid
flowchart LR
    CS[Configuration set] --> DI[Domain identity: MX and DKIM records]
    DI --> EI[Address identities: support@...]
    DI --> SM[SMTP user: send only]
```

- **Configuration set**: reputation metrics, bounce and complaint suppression, TLS required.
- **Domain identity**: proves you own the domain, and adds the MX and DKIM records to the public zone.
- **Address identities**: depend on the domain identity, so DKIM is ready first.
- **SMTP users**: one per external service, so you can rotate or remove one without touching the others.

> ✅ **Better:** give each service its own SMTP user. The book's reason: sharing credentials makes rotation and removal hard.

After deploy, two console steps remain: verify each address from its inbox, and request **production access**. Until then SES only sends to verified addresses.

<br>

---

<br>

<a id="s6"></a>
## 6. Book bug: the SMTP user ID

The book builds the construct ID from the domain **twice**:

```python
# book (section 10.4.1)
id=f"{domain_name}AT{domain_name}SmtpUser"
```

With one SMTP user that works. With two, the second ID is the same as the first, and CDK refuses:

```
RuntimeError: There is already a Construct with name 'example.comATexample.comSmtpUser'
```

I confirmed this in a scratch copy. The practice builds the ID from the **username** instead:

```python
# practice
id=f"{username}SmtpUser"
```

> ⚠️ **Pitfall:** the book's copy only fails when you add a second SMTP user. Tests with one user will not catch it.

> 👉 Build construct IDs from the thing that varies. A constant part of the ID cannot tell two resources apart.

<br>

---

<br>

<a id="s7"></a>
## 7. Example: build, test, synth

**What was built** ([`practice/10-domains-and-email`](practice/10-domains-and-email)):

| File | Role |
|------|------|
| `infra/stack.py` | `DomainEmailStack`: stage and public-zone flag as arguments |
| `infra/constructs/b1/dns.py` | public zone + DNS-validated cert; private zone + email-validated cert |
| `infra/constructs/b1/ses.py` | configuration set, domain identity, address identities, SMTP users |
| `infra/constructs/b2/dns.py`, `email.py` | wrappers |
| `app.py` | sandbox, staging (private only); production (public + private + SES) |

**Changes from the book:**

| Book | Practice | Why |
|------|----------|-----|
| stage read from SSM (`value_from_lookup`) | stage passed in | lookups need a real account |
| VPC from SSM lookup (`Vpc.from_lookup`) | `Vpc.from_vpc_attributes` with a placeholder ID | same reason |
| domain `real-life-iac.com` | `example.com` | reserved domain, safe for tests |
| SMTP ID from the domain twice | from the username | the bug in section 6 |

**Test results** (9 pass):

| Test | Checks |
|------|--------|
| `test_sandbox_has_only_a_private_zone_named_after_the_stage` | one zone, `sandbox.example.com.`, no SES |
| `test_staging_private_zone_is_attached_to_a_vpc` | zone is attached to the VPC |
| `test_production_has_public_and_private_zones` | two zones |
| `test_each_zone_gets_its_own_certificate` | 1 cert (private), 2 certs (production) |
| `test_production_ses_has_config_set_domain_and_address_identities` | 1 config set, 2 identities |
| `test_address_identity_waits_for_domain_identity` | `DependsOn` is set |
| `test_one_smtp_user_with_send_only_permission` | one IAM user |
| `test_two_smtp_users_build_with_the_fixed_id` | the fixed ID builds with two users |
| `test_duplicate_email_username_is_rejected` | section 8 |

**Real CLI results:**

```
cdk synth                 rc=0 (sandbox, staging, production)
cfn-lint (all three)      rc=0
```

<br>

---

<br>

<a id="s8"></a>
## 8. Error path: a duplicate username

If `email_usernames` lists `support` twice, both address identities get the same construct ID (the ID is the username plus the domain, with dots removed):

```
RuntimeError: There is already a Construct with name 'supportATexamplecomEmailIdentity' in Construct [Svc]
```

The test `test_duplicate_email_username_is_rejected` checks for `already a Construct with name`. It fails at synth, before any AWS call.

> ⚠️ **Pitfall:** CDK does not check whether an e-mail address is valid. `support` without a domain is accepted at synth. Validate addresses in the code that builds the list.

<br>

---

<br>

<a id="s9"></a>
## 9. What was not run

| Not run | Why |
|---------|-----|
| `cdk deploy` (three stacks) | needs a real domain and a registrar |
| Certificate e-mail approval | needs a real mailbox |
| Nameserver change and NS delegation | console steps on a real domain |
| SES identity verification and production access | needs a real domain and an AWS support request |
| Sending a test e-mail | needs SES out of the sandbox |

<br>

---

<a id="say-this"></a>

## 🎯 Interview lines ("Say this")

**Why have both public and private hosted zones?**
The public zone serves the internet. The private zone serves only the VPC, so internal names stay hidden.

**Why do private zones use email validation for certificates?**
ACM checks DNS from the public internet, and it cannot see records in a private zone.

**How do you send email from an app without a shared password?**
Verify the domain in SES, then give each service its own SMTP user with send-only permission.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
ZONES
public   example.com          production only, DNS-validated cert
private  <stage>.example.com  per stage, attached to VPC, email-validated cert

MANUAL (not automated)
approve certificate e-mail
change registrar nameservers to production zone NS
add NS record per private subdomain in public zone

SES
ConfigurationSet             reputation, suppression, TLS required
EmailIdentity (domain)       adds MX and DKIM to public zone
EmailIdentity (address)      depends on domain identity
IAM user (SMTP)              ses:SendRawEmail, one per service

BOOK BUG
SmtpUser ID built from domain twice -> fails with 2 users
fix: build the ID from the username

TESTS
synth only; no AWS call
duplicate e-mail username -> RuntimeError at synth
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
