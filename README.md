<a id="top"></a>

# ☁️ AWS CDK: Real-Life Infrastructure as Code, Study Notes

> **Source book:** *Real-Life Infrastructure as Code with AWS CDK* by André Sionek (2025), [`real-life-iac-with-aws-cdk.pdf`](real-life-iac-with-aws-cdk.pdf). 19 chapters + appendices A–C. Code repos: <https://github.com/Real-Life-IaC>
> **Status:** batches 1–5 done (chapters 01–19 and appendix A). Appendices B–F were read as reference only.

## 🗂️ Folder plan

| Folder | Book chapters | Focus |
|--------|---------------|-------|
| `00-Foundations` | 01 Infrastructure as Code · 02 CDK Toolkit | CloudFormation vs CDK, app/stack/construct, `cdk init` / `synth` / `deploy` |
| `01-CDK-Building-Blocks` | 03 Testing · 04 Assets · 05 Custom resources · 06 Construct packages | pytest for infra, bootstrap, S3/Docker assets, custom resources, sharing constructs |
| `02-Accounts-and-Platform` | 07 AWS Organization · 08 SSO · 09 Platform stack | accounts, Identity Center, KMS, GitHub OIDC, CloudTrail, VPC, alarms |
| `03-Domains-Email-Firewall` | 10 Domains and email · 11 Shared CloudFront firewall | Route 53, SES, WAF |
| `04-CI-CD` | 12 CI/CD pipeline · 19 Automated deployments | GitHub Actions, status checks, environments, branching |
| `05-Frontend-and-Events` | 13 React frontend · 14 Event-driven architecture | S3 + CloudFront, EventBridge, Firehose |
| `06-VPN-and-Networking` | 15 Creating a VPN | Client VPN with SAML, Transit Gateway |
| `07-Microservices` | 16 Microservices | API Gateway, Aurora Postgres, Docker Lambda, observability |
| `08-Best-Practices` | 17 Architecture · 18 Coding | everything as code, SSM sharing, naming, removal policies |
| `09-Appendix` | A AWS account setup · B–F reference | B–F (Poetry, Checkov, pre-commit, Makefile, GitHub Actions) read as reference, not written up |

**Convention:** each note is `NN-slug.md` (the book's chapter number). Each module folder has a `README.md` index. A `practice/` folder holds runnable examples, one subfolder per chapter, only where the chapter has code.

## 📊 Status

| Ch | Note | Read | Practice | Not run |
|----|------|------|----------|---------|
| 01 | [Infrastructure as Code](00-Foundations/01-infrastructure-as-code.md) | ✅ | [`cfn-lint` + `cdk synth`](00-Foundations/practice/01-infrastructure-as-code) ✅ | deploy |
| 02 | [AWS CDK Toolkit (CLI)](00-Foundations/02-cdk-toolkit.md) | ✅ | [`cdk ls` / `synth`, no-credentials error](00-Foundations/practice/02-cdk-toolkit) ✅ | deploy, `cdk diff`, update, destroy, Poetry steps |
| 03 | [Testing CDK constructs](01-CDK-Building-Blocks/03-testing-constructs.md) | ✅ | [7 pytest tests + break check](01-CDK-Building-Blocks/practice/03-testing-constructs) ✅ | deployment tests, LocalStack |
| 04 | [CDK assets](01-CDK-Building-Blocks/04-cdk-assets.md) | ✅ | [3 stacks synth + missing-path error](01-CDK-Building-Blocks/practice/04-cdk-assets) ✅ | bootstrap, deploy, Docker build and push |
| 05 | [Custom resources](01-CDK-Building-Blocks/05-custom-resources.md) | ✅ | [8 tests + synth of 2 stacks](01-CDK-Building-Blocks/practice/05-custom-resources) ✅ | deploy, Batch environment, Databricks call |
| 06 | [Construct packages](01-CDK-Building-Blocks/06-construct-packages.md) | ✅ | [5 tests + consumer synth, no-context error](01-CDK-Building-Blocks/practice/06-construct-packages) ✅ | publish, Git-tag install |
| 07 | [AWS Organization](02-Accounts-and-Platform/07-aws-organization.md) | ✅ | [5 tests + synth + cfn-lint](02-Accounts-and-Platform/practice/07-aws-organization) ✅ | **deploy (creates real accounts)** |
| 08 | [SSO access](02-Accounts-and-Platform/08-sso-access.md) | ✅ | [5 tests + synth + cfn-lint](02-Accounts-and-Platform/practice/08-sso-access) ✅ | deploy, console steps, profiles; IDs are placeholders |
| 09 | [Platform stack](02-Accounts-and-Platform/09-platform-stack.md) | ✅ | [9 tests + synth of 2 stages, cfn-lint warnings only](02-Accounts-and-Platform/practice/09-platform-stack) ✅ | deploy (VPC, NAT, CloudTrail cost money) |
| 10 | [Domains and email](03-Domains-Email-Firewall/10-domains-and-email.md) | ✅ | [9 tests + synth of 3 stacks, cfn-lint clean](03-Domains-Email-Firewall/practice/10-domains-and-email) ✅ | deploy, certificate e-mail, NS and SES steps; book SMTP-ID bug fixed |
| 11 | [Shared firewall (WAF)](03-Domains-Email-Firewall/11-shared-firewall.md) | ✅ | [5 tests + synth + cfn-lint](03-Domains-Email-Firewall/practice/11-shared-firewall) ✅ | deploy, CloudFront attach; invalid action passes synth (verified) |
| 12 | [CI/CD pipeline](04-CI-CD/12-ci-cd-pipeline.md) | ✅ | [workflows checked offline, 2 tests, Checkov with baseline](04-CI-CD/practice/12-ci-cd) ✅ | any GitHub run, branch protection, OIDC login, deploy |
| 13 | [React frontend](05-Frontend-and-Events/13-react-frontend.md) | ✅ | [8 tests + synth of 2 stacks, placeholder build](05-Frontend-and-Events/practice/13-react-frontend) ✅ | deploy, React build, live domain, browser check |
| 14 | [Event-driven architecture](05-Frontend-and-Events/14-event-driven-architecture.md) | ✅ | [7 tests + synth + cfn-lint](05-Frontend-and-Events/practice/14-event-driven) ✅ | `put_events` to AWS, Firehose delivery, archive replay |
| 15 | [Creating a VPN](06-VPN-and-Networking/15-creating-a-vpn.md) | ✅ | [8 tests + synth of 2 stacks + cfn-lint](06-VPN-and-Networking/practice/15-vpn) ✅ | deploy, SAML sign-in, VPN connection, TGW attach; SAML files are placeholders |
| 16 | [Microservices](07-Microservices/16-microservices.md) | ✅ | [10 tests + synth + cfn-lint (warnings only)](07-Microservices/practice/16-microservices) ✅ | deploy, Docker build, real service code, DB, SES; engine 16.3 changed to 16.13 |
| 17 | [Architecture best practices](08-Best-Practices/17-architecture-best-practices.md) | ✅ | [9 tests + synth of 6 stacks, cfn-lint (warnings only)](08-Best-Practices/practice/17-architecture) ✅ | deploy, Docker build, Organization, permission matrix |
| 18 | [Coding best practices](08-Best-Practices/18-coding-best-practices.md) | ✅ | [18 tests + synth + cfn-lint (warnings only)](08-Best-Practices/practice/18-coding) ✅ | deploy, alarm firing, live replacement test; `access_control` flagged legacy |
| 19 | [Automated deployments](04-CI-CD/19-automated-deployments.md) | ✅ | no runnable code, no practice | any GitHub Actions run, deploy, branch protection |
| A | [Setting up your AWS account](09-Appendix/A-aws-account-setup.md) | ✅ | no runnable code, no practice | everything (needs an account) |

## 🧭 Working rules

- **No AWS deploys.** The book's examples cost money and need an account. Everything is checked with `cfn-lint`, `cdk synth`, `pytest`, and error-path runs.
- Every practice example is **run locally** before a note is marked done. Each note says what was **not** run.
- The book's listings are sometimes inconsistent with its own output. Where that happened, the note says so (for example chapter 1, the `Retain` vs `Delete` deletion policy).
- Batches of about four chapters.

## 🔜 What is next

**Batch 5 done:** chapters 17 and 18 built and tested (9 and 18 tests pass), chapter 19 and appendix A read and noted (no runnable code). Batches 1–5 cover chapters 01–19 and appendix A. Appendices B–F were read as reference only.

<br>

[↑ Back to top](#top)
