<a id="top"></a>

# 🔁 04 - CI/CD

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapters 12 and 19.
> **Why this matters:** deploys by hand do not scale past one engineer. A pipeline runs the tests, the checks and the deploy the same way every time.

| # | Note | Status |
|---|------|--------|
| 12 | [CI/CD pipeline](12-ci-cd-pipeline.md) | ✅ read · workflows checked offline (checker, `poetry check`, synth, cfn-lint, Checkov with baseline) · **no GitHub run, no deploy** |
| 19 | [Automated deployments](19-automated-deployments.md) | ✅ read · no runnable code, so no practice · **no GitHub run, no deploy** |

Practice: [`12-ci-cd`](practice/12-ci-cd)

**Why this matters:** the pipeline deploys and people approve. The branching model decides how often that happens.

<br>

[↑ Back to top](#top) · [⬅ Course index](../README.md)
