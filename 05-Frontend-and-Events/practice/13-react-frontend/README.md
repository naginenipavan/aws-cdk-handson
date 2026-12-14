# Practice 13 - React frontend (static site)

Companion to [`05-Frontend-and-Events/13-react-frontend.md`](../../13-react-frontend.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/b1/static_site.py` | `B1StaticSite`: private bucket, OAI, CloudFront, A and CNAME records, `BucketDeployment` |
| `infra/constructs/b2/real_life_iac.py` | `B2ExampleStaticSite`: wires the construct with 403/404 rewrites |
| `infra/stack.py` | Imports the hosted zone, certificate and log bucket (by value, not SSM lookup) |
| `app.py` | `StaticSite-production` (with WAF) and `StaticSite-sandbox` (without) |
| `infra/constants.py` | Placeholder IDs (`111…`/`333…`/`444…`, `example.com`). Nothing is looked up. |
| `site/out/` | Placeholder `index.html` and `404.html` in place of `npm run build` output |
| `tests/test_static_site.py` | 8 tests, including a missing build folder error |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                      # expect 8 passed
cdk synth                             # expect rc 0 (writes cdk.out/)
cfn-lint cdk.out/StaticSite-production.template.json   # expect rc 4 (warnings only)
```

**Not included:** the React app, the real `npm run build` output, any deploy, the live domain, and the WAF rules.
