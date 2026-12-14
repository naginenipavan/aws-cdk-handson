# Practice 15 - Creating a VPN

Companion to [`06-VPN-and-Networking/15-creating-a-vpn.md`](../../15-creating-a-vpn.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/b2/vpn.py` | `B2Vpn` (SAML, Client VPN), `B2SharedTgw` (TGW + RAM), `B2SharedTgwAttachment` (skips the dummy ID), `resolver_ip()` |
| `infra/constructs/b2/saml/*.xml` | **Placeholder** SAML metadata, padded past 1,000 characters. Replace with the files from IAM Identity Center. |
| `infra/constants.py` | Placeholder account IDs, ARNs and the SSO group ID |
| `infra/stack.py` | `VpnStack`: management (VPN + TGW) or other accounts (attachment only) |
| `cdk.context.json` | Availability zones for the two placeholder accounts, so synth needs no AWS call. **Not** read from AWS. |
| `app.py` | `Vpn-management` and `Vpn-staging` |
| `tests/test_vpn.py` | 8 tests, including the resolver error case |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                      # expect 8 passed
cdk synth                             # expect rc 0 (writes cdk.out/)
cfn-lint cdk.out/Vpn-management.template.json cdk.out/Vpn-staging.template.json   # expect rc 0
```

**Not included:** any deploy, SAML sign-in, certificate import into ACM, RAM share, Transit Gateway attachment, Route 53 association, and any VPN connection.
