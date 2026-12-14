# Practice 16 - Microservices

Companion to [`07-Microservices/16-microservices.md`](../../16-microservices.md).

| Path | What it is |
|------|-----------|
| `infra/constructs/b1/api_gateway.py` | `B1ApiGateway`: HTTP API, custom domain, VPC link, JSON access logs, A record, `add_lambda_route` |
| `infra/constructs/b1/aurora_db.py` | `B1AuroraDB`: Aurora PostgreSQL 16.13, serverless v2 (0 to 1 ACU), KMS, VPN ingress |
| `infra/constructs/b1/docker_lambda.py` | `B1DockerLambdaFunction`: container image, VPC, 4-minute warm-up rule |
| `infra/constructs/b2/download_service.py` | Download service: bucket, API Lambda, permissions from helpers |
| `infra/constructs/b2/email_service.py` | Email service: events Lambda, SES permission, DLQ, trigger rule |
| `functions/*/Dockerfile.lambda`, `functions/*/code/` | **Placeholders** for the book's real service code |
| `infra/constants.py` | Placeholder IDs. Imports use `from_*`, so nothing is looked up. |
| `tests/test_microservices.py` | 10 tests, including the min-above-max capacity error case |

**Run:**

```bash
pip install -r requirements-dev.txt
python -m pytest                      # expect 10 passed
cdk synth                             # expect rc 0 (Docker images are staged, not built)
cfn-lint cdk.out/Microservices-sandbox.template.json   # expect rc 4 (four W3005 warnings)
```

**Not included:** any deploy, Docker build or push, the real service code, database access, SES send, and observability checks.
