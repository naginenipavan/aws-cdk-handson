# Practice 08 - SSO access (Identity Center)

Companion to [`02-Accounts-and-Platform/08-sso-access.md`](../../08-sso-access.md).

| Path | What it is |
|------|-----------|
| `infra/constants.py` | account IDs, instance ARN, group IDs: **placeholders** |
| `infra/constructs/l2/sso.py` | `PermissionSet` and `Assignment` wrappers, enums, principal/target objects |
| `infra/constructs/b1/sso.py` | Administrator, PowerUser, ReadOnly, Billing permission sets |
| `infra/constructs/b2/sso_assignments.py` | nine assignments: who gets which permission set, where |
| `infra/stack.py` | `SsoStack` with tags |
| `app.py` | deploys to the management account (placeholder ID) |
| `tests/test_sso.py` | 5 tests |

**Run:**

```bash
pip install -r requirements.txt
python -m pytest          # expect 5 passed
cdk synth                 # writes cdk.out/
```

**Before a real deploy:** replace every value in `infra/constants.py` with the IDs from your own Identity Center console, and create the groups there first. Then `aws sso login` and `cdk deploy --profile <management>`.

**Not included:** the deploy, the console steps, and the `~/.aws/config` profiles.
