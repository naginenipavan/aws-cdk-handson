# Practice 12 - CI/CD pipeline

Companion to [`04-CI-CD/12-ci-cd-pipeline.md`](../../12-ci-cd-pipeline.md).

| Path | What it is |
|------|-----------|
| `.github/workflows/pull-request.yaml` | draft PR on every push (book code 12.1) |
| `.github/workflows/status-checks.yaml` | tests, lint and Checkov on every push (book code 12.2) |
| `.github/workflows/deploy.yaml` | sandbox, staging, then production with approval (book code 12.4) |
| `.github/actions/setup/action.yaml` | composite: Python, Poetry, CDK (book code 12.3) |
| `.github/actions/deploy/action.yaml` | composite: OIDC login and `cdk deploy` (book code 12.5) |
| `.github/templates/pr_template.md` | PR body used by the draft PR workflow (my version) |
| `app.py`, `src/stack.py` | three stacks, `CiCd-sandbox`, `CiCd-staging`, `CiCd-production`, each with one private bucket |
| `checks/check_workflows.py` | offline checker for the YAML (stands in for actionlint) |
| `.checkov`, `.checkov.baseline` | Checkov settings and the known-findings baseline (my versions) |
| `.pre-commit-config.yaml`, `pyproject.toml` | lint and Poetry config (my minimal versions; the book does not show them) |

**Run:**

```bash
python checks/check_workflows.py .                    # expect OK
pip install -r requirements-dev.txt && python -m pytest   # expect 2 passed
cdk synth                                              # writes cdk.out/
checkov --config-file .checkov --baseline .checkov.baseline   # expect exit 0
poetry check                                           # needs Poetry 2
```

**Not included:** any GitHub Actions run, branch protection, environments, OIDC login, and any deploy. These need a GitHub repository and an AWS account.
