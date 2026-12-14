<a id="top"></a>

# 🔐 15 - Creating a VPN

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 15, book pages 217–237. Code repo: <https://github.com/Real-Life-IaC/ch-vpn>
> **Priority:** high. Developers reach the private databases through this VPN (chapter 16 depends on it).
> **Running example:** an AWS Client VPN in the management account, with logins through IAM Identity Center (SAML), and a shared Transit Gateway that other accounts attach to.
> **Status:** chapter read in full. Practice in [`practice/15-vpn`](practice/15-vpn): synth through the CLI, cfn-lint and 8 tests **pass**. **Not run:** any deploy, SAML sign-in, certificate import, RAM share, Transit Gateway attachment, or a VPN connection. The SAML files are placeholders.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why a VPN](#s1) | Lesson |
| 2 | [Client VPN with SAML login](#s2) | Lesson |
| 3 | [Split tunnel, DNS and sessions](#s3) | Lesson |
| 4 | [One shared Transit Gateway](#s4) | Lesson |
| 5 | [Attaching other accounts](#s5) | Lesson |
| 6 | [Example: what was built and tested](#s6) | Example |
| 7 | [Problems found in the book](#s7) | Lesson |
| 8 | [What was not run](#s8) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why a VPN

> **Client VPN** = a managed OpenVPN endpoint. A laptop joins a private network and reaches private subnets, as if it were in the office.

Databases in private subnets have no public address. A VPN is the way a developer reaches them, without opening the database to the internet.

```mermaid
flowchart LR
    LAP[Laptop + VPN client] -->|SAML login| IDP[Identity Center]
    LAP -->|TLS tunnel| CVPN[Client VPN endpoint]
    CVPN --> VPC[VPC private subnets]
    CVPN -.->|10.0.0.0/8| TGW[Shared Transit Gateway]
    TGW --> OTHER[Other accounts]
```

> 👉 The VPN is the only way in. Its security group and authorization rules decide who reaches what.

<br>

---

<br>

<a id="s2"></a>
## 2. Client VPN with SAML login

The book uses **federated** authentication: users sign in with Identity Center, and the VPN trusts the SAML assertion.

Two SAML applications are needed:

| Application | Purpose |
|-------------|---------|
| Client VPN | Connects the VPN client |
| Self-service portal | Lets users download their VPN configuration |

The server certificate is imported into ACM. Its ARN is read from `/vpn/server-certificate/arn`.

> ⚠️ **Pitfall:** the SAML metadata files come from Identity Center. They are not in the book's code, so the practice ships placeholders. CDK warns, and cfn-lint reports **E3033**, when SAML metadata is under 1,000 characters. The placeholders are padded past that length, and they are labelled as not real.

<br>

---

<br>

<a id="s3"></a>
## 3. Split tunnel, DNS and sessions

| Setting | Value | Meaning |
|---------|-------|---------|
| Client CIDR | `192.168.0.0/18` | Addresses handed to clients. It must not overlap any VPC. |
| Authorization | `10.0.0.0/8` for the SSO VPN group | Only this group reaches the private networks |
| Split tunnel | On | Only `10.0.0.0/8` goes through the VPN. Other traffic stays local. |
| Session timeout | 10 hours | Users sign in again after 10 hours |
| DNS server | VPC base address + 2 (`x.x.x.2`) | The VPC resolver, so private names resolve |

> ✅ **Better:** the resolver address is `network + 2`. The practice computes it in `resolver_ip()` and rejects a bad CIDR with a clear error, so a typo fails at synth time.

The book also creates a route from each VPN subnet to `10.0.0.0/8`.

<br>

---

<br>

<a id="s4"></a>
## 4. One shared Transit Gateway

A **Transit Gateway** (TGW) is a hub that connects many VPCs. The book creates one in the management account and shares it with the whole organization through **AWS RAM**.

- `auto_accept_shared_attachments` is enabled, so other accounts can attach without a manual accept.
- The RAM share uses the organization ARN from `/platform/orgs/organization/arn`.

> 👉 One hub means one place to manage routes, instead of one VPN link per account.

<br>

---

<br>

<a id="s5"></a>
## 5. Attaching other accounts

Each other account attaches its private subnets to the shared TGW and routes `10.0.0.0/8` through it.

The book reads the TGW ID with `value_from_lookup`. Until the TGW exists, the ID is the placeholder `dummy-value-for-…`, and the construct **skips the attachment**. The practice does the same and tests it.

| Step | Where | Automated? |
|------|-------|-----------|
| Create the TGW | Management account | Yes (CDK) |
| Share it with the org | Management account | Yes (RAM) |
| Attach private subnets | Each account | Yes, after the real ID is set |
| Associate the Route 53 private zone with the VPC | Each account | **No**, manual CLI step in the book |

<br>

---

<br>

<a id="s6"></a>
## 6. Example: what was built and tested

The practice has two stacks: `Vpn-management` (VPN + TGW) and `Vpn-staging` (attachment only).

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **8 passed** |
| Client VPN: federated, split tunnel, 10 hours, DNS `x.x.x.2`, self-service on | passes |
| Authorization rule: `10.0.0.0/8` for the SSO group | passes |
| Two SAML providers from the metadata files | passes |
| TGW shared with the organization, not external | passes |
| Dummy TGW ID skips the attachment (no routes) | passes |
| Real TGW ID adds the attachment and routes 10/8 to the private subnets | passes |
| Resolver calculation, and a bad CIDR is rejected | passes (**error case**) |
| `cdk synth` (CLI) | rc 0 for both stacks |
| `cfn-lint` | rc 0 for both stacks |

**Two things to know about the synth:**

1. CDK looks up availability zones for each account. Without AWS credentials this fails with `Need to perform AWS calls`. The practice stores a `cdk.context.json` with **placeholder zone names** (`us-east-1a/b/c`) for the two placeholder accounts. A real account needs the real zones from `cdk synth` with credentials.
2. The book's `value_from_lookup` calls are replaced with constants, the same way as chapter 13.

<br>

---

<br>

<a id="s7"></a>
## 7. Problems found in the book

| Problem | What was done |
|---------|---------------|
| The SAML metadata files are not in the chapter | Placeholders, padded past the 1,000-character minimum |
| The TGW ID is read with a lookup that needs credentials | Replaced with a constant; the dummy-ID skip is kept and tested |
| The Route 53 association is a manual step | Documented in section 5, not automated |
| The Bastion Host box near the end of the chapter | Not built here (an aside, not a required part) |

<br>

---

<br>

<a id="s8"></a>
## 8. What was not run

- **No deploy.** No VPN endpoint, TGW, RAM share or certificate exists.
- **No SAML sign-in.** Identity Center setup and the group ID are placeholders.
- **No VPN connection.** Split tunnel, DNS resolution and the 10-hour timeout are untested on a real client.
- **Unverified:** that the real Identity Center metadata passes the same checks as the padded placeholder.

> 👉 The VPN is the one piece of this chapter that is easy to get subtly wrong. Test the connection from a laptop before you rely on it.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**How do engineers reach private databases?**
Through a Client VPN endpoint. Users sign in with SAML through Identity Center and get a tunnel to the private subnets.

**Why split tunnel?**
Only private traffic goes through the VPN, so normal browsing does not.

**Why use one Transit Gateway for the whole organization?**
One hub holds the routes for every account, and RAM shares it without copying it into each account.

**What is the DNS server address for a VPC?**
The base address plus two, so `10.144.0.2` for a `10.144.0.0/16` VPC.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
CLIENT VPN
federated SAML, two apps (VPN + self-service portal)
client CIDR 192.168.0.0/18 (must not overlap)
authorize 10.0.0.0/8 for the SSO VPN group
split tunnel on, 10-hour session
DNS server = VPC base + 2

TRANSIT GATEWAY
created in management, shared via RAM with the org
auto_accept_shared_attachments
other accounts: attach private subnets, route 10/8 to TGW

PLACEHOLDERS
dummy-value-for-... TGW ID -> skip attachment
SAML metadata must be 1000+ characters (F3033)
cdk.context.json holds AZ names for synth without AWS

MANUAL
Route 53 private zone association to the VPC

NOT RUN
deploy, SAML sign-in, VPN connection, TGW attach
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
