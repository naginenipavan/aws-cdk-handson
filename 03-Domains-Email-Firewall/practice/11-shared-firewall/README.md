# Practice 11 - Shared CloudFront firewall

Companion to [`03-Domains-Email-Firewall/11-shared-firewall.md`](../../11-shared-firewall.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/l2/waf.py` | L2 layer over `CfnWebACL`: enums, managed rule, rate rule, `WebAcl` |
| `infra/constructs/b2/firewall.py` | one Web ACL: throttle 2000 requests per IP, four AWS managed rule groups |
| `infra/stack.py` / `app.py` | `FirewallStack` in `us-east-1` (required for CLOUDFRONT scope) |
| `tests/test_firewall.py` | 5 tests |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                       # expect 5 passed
cdk synth --output /tmp/cdk-11
cfn-lint /tmp/cdk-11/Firewall-production.template.json   # expect exit 0
```

**Error case to try:** change `default_action=WebAclAction.ALLOW` in `infra/constructs/b2/firewall.py` to `"deny"`. Synth and cfn-lint both still pass, and the template's `DefaultAction` becomes empty. The error appears only at deploy, which is not run here.
