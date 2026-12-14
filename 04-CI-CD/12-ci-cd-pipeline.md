<a id="top"></a>

# 🔁 12 - Implementing a CI/CD Pipeline

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 12, book pages 145–161. Code repo: <https://github.com/Real-Life-IaC/ch-implementing-cicd>
> **Priority:** high. It turns the earlier manual deploys into a repeatable process.
> **Status:** chapter read in full. Practice in [`practice/12-ci-cd`](practice/12-ci-cd): the workflows were **checked offline** (my YAML checker, `poetry check`, `cdk synth`, cfn-lint, and Checkov with a baseline), and the demo tests **pass**. **Not run:** any GitHub Actions run, branch protection, environments, OIDC login, and any deploy. None of these can run without a GitHub repository and an AWS account.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Why a pipeline](#s1) | Lesson |
| 2 | [Draft pull requests](#s2) | Lesson |
| 3 | [Status checks: test, lint, Checkov](#s3) | Lesson |
| 4 | [Composite actions](#s4) | Lesson |
| 5 | [Deploy: sandbox, staging, production](#s5) | Lesson |
| 6 | [Branch protection and environments](#s6) | Lesson |
| 7 | [Example: what was checked](#s7) | Example |
| 8 | [Problems found in the book](#s8) | Lesson |
| 9 | [What was not run](#s9) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Why a pipeline

> **CI/CD** = **continuous integration** (every push runs the tests) and **continuous delivery** (merged code deploys on its own, through the same steps).

Manual deploys work for learning. They fail once several engineers deploy often. The book uses **GitHub Flow**: short branches, a pull request, a review, then a merge to `main`.

> 👉 The pipeline is the only thing allowed to deploy. Humans approve; they do not run `cdk deploy`.

<br>

---

<br>

<a id="s2"></a>
## 2. Draft pull requests

A push to any branch except `main` opens a **draft PR** titled `Merge <branch>`, with a standard body.

| Part | Value |
|------|-------|
| Trigger | `push`, except `main` |
| Runner | `ubuntu-latest` |
| Permission | `pull-requests: write` |
| Step | `gh pr create --draft --body-file …/pr_template.md` |
| Failure handling | `continue-on-error: true` (a PR that already exists is fine) |

> ⚠️ **Pitfall:** by default, GitHub Actions cannot create PRs. If you see `permission denied`, check the repository and organization settings for "allow GitHub Actions to create and approve pull requests".

> ✅ **Better:** the template gives reviewers the same questions every time, and the draft tells them the work is not ready to merge.

<br>

---

<br>

<a id="s3"></a>
## 3. Status checks: test, lint, Checkov

Every push runs three jobs side by side:

```mermaid
flowchart LR
    P[Push] --> T[Test: pytest and coverage]
    P --> L[Lint: pre-commit]
    P --> C[Checkov: cdk synth then scan]
```

| Job | Runs | Notes |
|-----|------|-------|
| Test | `poetry run python -m pytest`, then coverage | installs only the `test` group |
| Lint | `poetry run pre-commit run --all-files` | the repo's own hook config |
| Checkov | `cdk synth`, then `checkov --config-file .checkov --baseline .checkov.baseline` | scans the **synthesized templates**, not the Python |

Two details from the book:

- Each job installs **only its own Poetry group** (`--with test`, `--with lint`, `--with checkov`). Jobs stay small and fast.
- Checkov reads CloudFormation, so it sees what CloudFormation sees, including the generated names.

> ⚠️ **Pitfall:** Checkov fails on real findings. The **baseline** file records known findings so they stop blocking. It hides the finding, so review the baseline in each PR that changes it.

> 👉 Scan the synthesized template, not the Python source. The Python can look fine while the template is not.

<br>

---

<br>

<a id="s4"></a>
## 4. Composite actions

Steps repeated across jobs move into a **composite action**: a folder with `action.yaml`.

| Action | Does |
|--------|------|
| `.github/actions/setup` | Python, Poetry and the CDK CLI (versions are inputs) |
| `.github/actions/deploy` | setup, `poetry install`, OIDC login, `cdk deploy <stack> --force` |

```yaml
- name: Set Up Environment
  uses: ./.github/actions/setup
```

> ⚠️ **Pitfall:** in a composite action, every `run:` step needs a `shell:` line. GitHub rejects the step without it. The practice's checker catches this (section 7).

> ✅ **Better:** pin versions as inputs with defaults (the book's `poetry_version: 1.7.1`). A new Poetry release then cannot change your pipeline without a commit.

<br>

---

<br>

<a id="s5"></a>
## 5. Deploy: sandbox, staging, production

The deploy workflow has three jobs. Which run depends on how the change arrives:

```mermaid
flowchart LR
    L[PR labelled sandbox deploy] --> S1[Deploy sandbox]
    M[Merge to main] --> S2[Deploy sandbox]
    M --> S3[Deploy staging]
    S2 --> P[Deploy production]
    S3 --> P
```

| Job | Runs when | Environment |
|-----|-----------|-------------|
| `deploy-sandbox` | the PR has the `:test_tube: sandbox deploy` label, or `main` changes | sandbox |
| `deploy-staging` | `main` changes | staging |
| `deploy-production` | after both above succeed, and a reviewer approves | production |

Key settings:

- `id-token: write` lets the job request the OIDC token (section 3 of chapter 9).
- `environment:` makes GitHub apply that environment's protection rules and variables.
- `concurrency:` stops two deploys to one stage running at once.
- `needs:` makes production wait for sandbox and staging.

> ⚠️ **Pitfall:** `--force` only means "deploy even with no changes" (checked in `cdk deploy --help`). It does not set an approval mode. CDK's default `--require-approval broadening` still asks before IAM permission changes, and the book's job does not set it. The practice has no IAM change, and I did not test a non-interactive run, so **this is unverified**. Watch the first real run, or set `--require-approval never` on purpose.

> 👉 Use the environment, not the branch, to decide who can deploy where. Branches change; environments are the audit point.

<br>

---

<br>

<a id="s6"></a>
## 6. Branch protection and environments

Some settings live in GitHub, not in code. The book sets them by hand.

**Branch protection on `main`** (Settings → Branches):

- require a pull request before merging, with approvals
- require the status checks **Checkov**, **Lint**, **Test** and **Sandbox Deploy** to pass

**Environments** (Settings → Environments): `sandbox`, `staging`, `production`.

| Environment | Branch rule | Reviewers | Variables |
|-------------|-------------|-----------|-----------|
| sandbox | any | none | `AWS_REGION`, `ROLE_TO_ASSUME` |
| staging | `main` only | none | same two |
| production | `main` only | **required** | same two |

Each environment has its own `ROLE_TO_ASSUME`, taken from that account's `GithubOidcDeployerRole`.

> ⚠️ **Pitfall:** status check names appear in the list only after the workflow has run once. If they are missing, push first, then return to the settings.

> ✅ **Better:** the book mentions **rulesets**, which apply the same rules to many repositories. Use them if you have more than one repo.

<br>

---

<br>

<a id="s7"></a>
## 7. Example: what was checked

**What was built** ([`practice/12-ci-cd`](practice/12-ci-cd)):

| Path | Role |
|------|------|
| `.github/workflows/*.yaml` | the three book workflows (draft PR, status checks, deploy) |
| `.github/actions/setup`, `deploy` | the two composite actions |
| `app.py`, `src/stack.py` | three stacks, `CiCd-sandbox`, `CiCd-staging`, `CiCd-production`, each with one private bucket |
| `tests/test_bucket.py` | 2 tests |
| `checks/check_workflows.py` | offline YAML checker (stands in for actionlint) |
| `.checkov`, `.checkov.baseline` | Checkov config and baseline (my versions) |
| `pyproject.toml`, `.pre-commit-config.yaml` | Poetry and lint config (my minimal versions) |

**What the checker tests:**

- every workflow has `on` and `jobs`; every job has a runner and steps
- every `needs:` names a real job
- every local `uses: ./…` path exists
- every composite `run:` step has a `shell:`
- every deploy job has an `environment:`

**Real results:**

| Check | Result |
|-------|--------|
| `python checks/check_workflows.py .` | **OK** (3 workflows, 2 actions) |
| checker, `needs` typo (`deploy-sandboxx`) | **rc=1**, names the unknown job |
| checker, missing `shell:` in composite | **rc=1**, names the step |
| `python -m pytest` | **2 passed** |
| `cdk synth` | **rc=0** (three stacks) |
| cfn-lint, three templates | **rc=0** each |
| `poetry check` (Poetry 2.5.3) | **rc=0**, with deprecation warnings for `[tool.poetry]` name, version, description, authors (they belong under `[project]`) |
| `checkov` before baseline | **24 passed, 3 failed** |
| `checkov` with baseline (workflow command) | **rc=0** |

**The three Checkov failures** are **CKV_AWS_18**, *"S3 bucket has access logging enabled"*, one per stack. The demo bucket has no access logs. The baseline records the three findings so the pipeline passes.

> ⚠️ **Pitfall:** the proper fix is to point the bucket at chapter 9's access-logs bucket. The baseline is the book's shortcut for a demo. Do not copy the baseline into a real project without deciding on each finding.

<br>

---

<br>

<a id="s8"></a>
## 8. Problems found in the book

| Where | Problem | Practice |
|-------|---------|----------|
| section 12.3.1 | text says "Notice in **Code 13.5**" for the composite action. The listing is **Code 12.5** | refers to 12.5 |
| section 12.3 | deploy uses `cdk deploy --force` and no `--require-approval`, so IAM changes may still ask for approval | left as in the book; unverified risk (section 5) |
| section 12.2 | `.checkov`, `.checkov.baseline`, `pyproject.toml` and `.pre-commit-config.yaml` are referenced but **not listed** | written by me, minimal |
| section 12.2.1 | the setup action defaults to Python `3.11` and Poetry `1.7.1` | kept as in the book |

<br>

---

<br>

<a id="s9"></a>
## 9. What was not run

| Not run | Why |
|---------|-----|
| Any GitHub Actions run | there is no GitHub repository here |
| `actionlint` | not installed; the checker is a partial stand-in |
| `pre-commit run --all-files` (the lint job) | needs the hook repositories downloaded from GitHub |
| `poetry install` with groups | the lock file is not generated here |
| OIDC login and `cdk deploy` | needs a repository and AWS accounts |
| Branch protection, environments, and label-triggered sandbox deploy | GitHub settings, done by hand in the book |

<br>

---

<a id="say-this"></a>

## 🎯 Interview lines ("Say this")

**What runs on every push?**
Tests, lint and a Checkov scan of the synthesized templates, in parallel.

**How does a deploy get to production?**
Merge to `main`, deploy to sandbox and staging, then a reviewer approves the production job.

**Why use composite actions?**
They hold shared steps, such as setup and deploy, in one place, so every job uses the same version of each step.

**Why does the pipeline use OIDC?**
It gets short-lived AWS credentials, so the repository holds no access keys.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
WORKFLOWS
pull-request.yaml     draft PR on push (not main)
status-checks.yaml    test + lint + checkov on push
deploy.yaml           sandbox (label or main), staging (main), production (needs both, approval)

COMPOSITE ACTIONS
setup     python + poetry + cdk (inputs, versions pinned)
deploy    setup + poetry install + OIDC login + cdk deploy <stack> --force

KEYWORDS
permissions: id-token: write     OIDC token
environment:                     protection rules + variables
concurrency:                     one deploy per stage at a time
needs:                           wait for other jobs
if:                              label or branch test

CHECKOV
scans cdk.out templates; baseline hides known findings
CKV_AWS_18 access logging: fix it, or accept in baseline

GOTCHAS
composite run: needs shell:
status check names appear after first run
--force skips only the no-changes check; IAM approval default still applies (unverified in CI)

NOT RUN
GitHub run, branch protection, OIDC login, any deploy
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
