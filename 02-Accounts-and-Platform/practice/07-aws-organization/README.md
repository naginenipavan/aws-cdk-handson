# Practice 07 - AWS Organization

Companion to [`02-Accounts-and-Platform/07-aws-organization.md`](../../07-aws-organization.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/l2/orgs.py` | L2 wrappers over `CfnOrganization`, `CfnOrganizationalUnit`, `CfnAccount` |
| `infra/constructs/b2/organization.py` | the organization: `HigherEnv` and `LowerEnv` OUs, three accounts |
| `infra/stack.py` | `OrgsStack` |
| `tests/test_organization.py` | 5 tests |

**Run:**

```bash
pip install -r requirements.txt
python -m pytest          # expect 5 passed
cdk synth                 # writes cdk.out/
cfn-lint cdk.out/Orgs.template.json   # optional: CloudFormation lint, no AWS call
```

> ⚠️ **Do not deploy casually.** `cdk deploy` **creates real AWS accounts**. The emails in `b2/organization.py` are placeholders (`@example.com`): replace them with your own alias addresses before any real deploy.
