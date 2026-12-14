<a id="top"></a>

# 🔀 19 - Automated Deployments

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 19, book pages 312–322.
> **Priority:** high. The rule is simple: the pipeline deploys, people approve. The branching model decides how often that happens.
> **Running example:** GitHub Flow, where `main` deploys to staging and sandbox, then to production after a manual approval.
> **Status:** chapter read in full. **No practice folder:** the chapter has no runnable code. The pipeline itself is in [chapter 12](12-ci-cd-pipeline.md). **Not run:** any GitHub Actions run, any deploy, any branch protection.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why automate](#s1) | Lesson |
| 2 | [Choosing a CI/CD tool](#s2) | Lesson |
| 3 | [Branching strategies](#s3) | Lesson |
| 4 | [GitHub Flow in practice](#s4) | Lesson |
| 5 | [Build once, deploy anywhere](#s5) | Lesson |
| 6 | [What was not run](#s6) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why automate

The book lists six benefits of a CI/CD process:

| Benefit | Why |
|---------|-----|
| Reliability | Manual deploys are prone to human error |
| Collaboration | Engineers get comfortable creating and deploying infrastructure |
| Quality | Continuous testing catches bugs early |
| Speed | More frequent deploys deliver features faster |
| Feedback | Each deploy produces insight |
| Time | Engineers spend less time on deploy chores |

> 👉 Always deploy through the pipeline. The only place the book allows a manual `cdk deploy` is the sandbox, and even there it prefers the pipeline.

<br>

---

<br>

<a id="s2"></a>
## 2. Choosing a CI/CD tool

The book lists AWS CodePipeline, GitLab CI, CircleCI, Travis CI and Jenkins. It says the tool should integrate with your version control, support your branching strategy, and fit the team's tools.

The book's pick is **GitHub Actions**, which it finds the most developer-friendly, with the most features, and the best integration with GitHub. The book also says it is worth trying **CDK Pipelines** (the CDK's own pipeline construct).

> ✅ **Better:** pick the tool that fits your team and repo host. The book itself calls its choice a preference, not a rule.

<br>

---

<br>

<a id="s3"></a>
## 3. Branching strategies

The book covers four models and says you do not have to pick just one.

| Model | Branches | Deploy rule (from the book) | Book's view |
|-------|----------|-----------------------------|-------------|
| **GitFlow** | feature, develop, release, hotfix, main | `main` → production, `develop` → staging, feature branches → sandbox | Suits scheduled releases. It does not address CI/CD or frequent releases well |
| **GitLab Flow** | covered in the book | not detailed here | Covered in the book |
| **GitHub Flow** | `main` plus short-lived feature branches | `main` → staging and sandbox; after staging succeeds, manual approval → production | The book's choice |
| **Trunk-based** | `main` only, short branches allowed | commit to the trunk; tags and automation keep it deployable | Fits CI/CD. The book used it for frontend projects |

<br>

---

<br>

<a id="s4"></a>
## 4. GitHub Flow in practice

**Deployment rule** (the book's Figure 19.7):

| Step | Target |
|------|--------|
| Merge to `main` | Staging and sandbox deploy automatically |
| Staging succeeds | Pipeline requests **manual approval** |
| Approved | Production deploy |

**Keep the feature branch current with `rebase`, not `merge`.** The book's command:

```bash
git rebase origin/main
```

The book says to rebase the feature branch onto `main` instead of merging `main` into it, which keeps the history clean.

> ⚠️ **Pitfall:** the sandbox is where a change first runs in the cloud. It does not prove the change is safe for production. The approval step is the gate.

<br>

---

<br>

<a id="s5"></a>
## 5. Build once, deploy anywhere

> **BODA** (Build Once, Deploy Anywhere) = build an artifact once, leave it unchanged, and move it through every environment.

The book's benefits:

1. Building once cuts deploy time, because the artifact is not rebuilt for each environment.
2. The same immutable artifact gives consistency. What you tested is what you deploy.
3. One artifact in every environment reduces configuration drift.

The book agrees with the practice, but says implementing it with CDK is **a bit of overengineering in most situations**. Its alternative: lock every dependency version and deploy the same CDK stack to each environment. Then what you tested in lower environments is what reaches production, even if the artifact is rebuilt. Use full BODA only with a good reason.

<br>

---

<br>

<a id="s6"></a>
## 6. What was not run

- **No practice code.** The chapter has no runnable code, so there is no test folder.
- **No GitHub Actions run, no deploy, no branch protection.** These need a repository, an account and approvals.
- **Not checked:** the `git rebase` steps on a real repository.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**Why GitHub Actions?**
The book prefers it for developer-friendliness, its feature set, and its tight integration with GitHub.

**Why GitHub Flow?**
Short branches, `main` is always deployable, and frequent deploys. GitFlow's separate develop and release branches add overhead for CI/CD.

**Why rebase the feature branch instead of merging `main` into it?**
A rebase keeps the feature history clean. The book prefers it over a merge from `main`.

**What is BODA?**
Build an artifact once and deploy that same artifact to every environment, so what you tested is what you ship.

**Who should deploy to production?**
The pipeline, after staging succeeds and a person approves. Nobody runs `cdk deploy` by hand.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
TOOL
GitHub Actions (the book's pick); CDK Pipelines worth trying

BRANCHING
GitFlow: feature->sandbox, develop->staging, main->production
GitHub Flow: main->staging+sandbox, approval->production
Trunk-based: commit to trunk, tags and automation

GITHUB FLOW
merge to main -> staging + sandbox
staging ok -> manual approval -> production
keep branches current: git rebase origin/main

BODA
build once, same artifact everywhere
a bit of overengineering; lock deps + same stack is often enough

RULE
deploy through the pipeline, never by hand (sandbox included)

NOT RUN
GitHub Actions run, deploy, branch protection
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
