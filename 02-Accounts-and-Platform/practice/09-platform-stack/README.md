# Practice 09 - Platform stack

Companion to [`02-Accounts-and-Platform/09-platform-stack.md`](../../09-platform-stack.md).

| Path | What it is |
|------|-----------|
| `infra/stack.py` | `PlatformStack`: SSM stage parameter, KMS, GitHub OIDC, CloudTrail, access logs, VPC, alarms |
| `infra/constructs/b2/` | the book's B2 constructs (KMS, OIDC, CloudTrail, access logs, network, alarms) |
| `infra/constructs/b1/` | `B1AlarmGroup` (SNS fan-out) and `B1BillingAlarm` |
| `infra/constants.py` | **placeholders**: account IDs, GitHub org (`your-org`), alarm e-mails |
| `app.py` | staging (`10.80.0.0/16`, 2 AZs, 0 NAT) and production (`10.16.0.0/16`, 3 AZs, 1 NAT) |
| `cdk.context.json` | cached AZ names so synth works offline |
| `tests/test_platform.py` | 9 tests, including one error-path test |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                       # expect 9 passed
cdk synth --output /tmp/cdk-09         # or plain `cdk synth` (cdk.out/ is git-ignored)
cfn-lint /tmp/cdk-09/Platform-production.template.json   # exit 4 = warnings only
```

**Not included:** deploy. Deploying creates a VPC, NAT gateways and a CloudTrail trail, which cost money.
