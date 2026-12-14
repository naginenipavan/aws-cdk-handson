# Practice 10 - Domains and email

Companion to [`03-Domains-Email-Firewall/10-domains-and-email.md`](../../10-domains-and-email.md).

| Path | What it is |
|------|-----------|
| `infra/stack.py` | `DomainEmailStack` (stage and public-zone flag are arguments) |
| `infra/constructs/b1/dns.py` | public zone + DNS-validated certificate; private zone + email-validated certificate |
| `infra/constructs/b1/ses.py` | SES configuration set, domain identity, address identities, SMTP users |
| `infra/constructs/b2/` | wrappers: public zones (production only), private zones, email services |
| `infra/constants.py` | **placeholders**: domain `example.com`, account IDs, VPC ID |
| `tests/test_dns_email.py` | 9 tests, including a duplicate-username error test and the SMTP-ID fix |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                       # expect 9 passed
cdk synth --output /tmp/cdk-10         # three stacks: sandbox, staging, production
```

**Changes from the book:**
- Stage is passed in, not read from SSM, and the VPC is a fixed placeholder ID, not a lookup. Lookups need a real account.
- SMTP user construct ID includes the username. The book's version fails with two SMTP users (see the note).

**Not included:** the manual steps (certificate e-mail approval, nameserver change, NS delegation, SES production access). Those need a real domain and console access.
