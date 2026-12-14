<a id="top"></a>

# 🧩 16 - Microservices

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 16, book pages 238–273. Code repo: <https://github.com/Real-Life-IaC/ch-microservices>
> **Priority:** high. It ties every earlier chapter together: VPC, VPN, KMS, SES, EventBridge, CI/CD.
> **Running example:** the book's eBook download service. A form submission creates a single-use link, an email sends it, and a click validates it and returns an S3 pre-signed URL.
> **Status:** chapter read in full. Practice in [`practice/16-microservices`](practice/16-microservices): synth, cfn-lint (warnings only) and 10 tests **pass**. **Not run:** any deploy, Docker image build, the real service code, database access, SES send, or any AWS call.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Microservices, and when not to use them](#s1) | Lesson |
| 2 | [The service architecture (C4)](#s2) | Lesson |
| 3 | [API Gateway with a VPC link](#s3) | Lesson |
| 4 | [Aurora Serverless, scaling to zero](#s4) | Lesson |
| 5 | [Docker Lambda and the warm-up rule](#s5) | Lesson |
| 6 | [Download and email services](#s6) | Lesson |
| 7 | [Observability](#s7) | Lesson |
| 8 | [Example: what was built and tested](#s8) | Example |
| 9 | [Problems found in the book](#s9) | Lesson |
| 10 | [What was not run](#s10) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. Microservices, and when not to use them

> **Microservices** = small services, each with one business job, that talk over a network and deploy on their own.

The book is open about its choice: for an eBook download the architecture is **over-engineered**. It shows the pattern anyway.

| Use microservices when | Avoid them when |
|------------------------|-----------------|
| Many teams change different parts | One small team owns everything |
| Parts scale very differently | Load is small and even |
| Parts must fail independently | A single failure should stop everything |

> ⚠️ **Pitfall:** services that read each other's tables, share an ORM model, or share one API gateway are a **distributed monolith**. You get the cost of microservices without the benefit.

<br>

---

<br>

<a id="s2"></a>
## 2. The service architecture (C4)

The book uses the **C4 model** (context, containers, components, code). Two services, each with its own schema in one database:

```mermaid
flowchart LR
    SITE[Static site] -->|POST /download| API[API Gateway]
    API --> DL[Download service]
    DL -->|book.requested| BUS[(EventBridge)]
    BUS --> EM[Email service]
    EM -->|SES| MAIL[Inbox]
    SITE -->|GET /download/token| API
```

The book's database choice is a **single database, separate schemas**. It is cheaper than separate databases, and it still keeps each service's tables apart.

| Event | Producer | Consumer |
|-------|----------|----------|
| `book.requested` | Download | Email (sends the link) |
| `book.downloaded` | Download | Email (marks the address valid) |
| `ebookEmail.sent`, `mailing.created` | Email | none in the book |

> 👉 Each service exposes its own API and owns its data. Only events cross the boundary.

<br>

---

<br>

<a id="s3"></a>
## 3. API Gateway with a VPC link

The book uses an **HTTP API** (cheaper and faster than a REST API). Its construct `B1ApiGateway`:

- Creates a **custom domain** (`api.example.com`) with a TLS 1.2 policy and an A record.
- Adds a **VPC link** so the API can reach Lambdas in private subnets.
- Enables **access logs** in JSON. The stage is an L1 `CfnStage` because the L2 stage does not expose the log setting.
- Sets CORS to the site's own origins.

> ✅ **Better:** the API is allowed only from the site's origins. `disable_execute_api_endpoint=True` also blocks the default `execute-api` URL, so callers must use the custom domain.

The book's text describes an `add_lambda_route` helper but does not show its code. The practice writes it with two routes: the path itself and `{proxy+}` below it.

<br>

---

<br>

<a id="s4"></a>
## 4. Aurora Serverless, scaling to zero

The database is **Aurora PostgreSQL**, serverless v2, in private subnets:

| Setting | Value |
|---------|-------|
| Encryption | On, with the platform KMS key (chapter 9) |
| Credentials | Generated into Secrets Manager |
| Scaling | Min 0 ACU, max 1 ACU |
| Backups | 15 days |
| Logs | PostgreSQL log to CloudWatch |
| Network | Port 5432 from the VPN CIDR and from the two service security groups |

With 0 ACU, the database pauses after a few minutes without traffic. The first request after a pause can take up to 15 seconds.

> ⚠️ **Pitfall:** open connections stop Aurora from pausing. A connection pool that stays open keeps the database running and keeps the bill going.

**Engine version:** the book uses `VER_16_3`. cfn-lint reports it as **deprecated for new clusters** (W3690), so the practice uses `VER_16_13`.

<br>

---

<br>

<a id="s5"></a>
## 5. Docker Lambda and the warm-up rule

The Lambdas are **container images**, so each one carries its own dependencies. `B1DockerLambdaFunction` builds the image from a folder and a Dockerfile, runs in the VPC, and can attach a dead-letter queue.

A rule pings the function every **4 minutes** with `{"warmup": true}`. This keeps the Lambda warm, so a cold start does not hit the user's request.

> 👉 The warm-up is a cost trade. It runs 360 times a day, which is cheap, and it hides most cold starts.

<br>

---

<br>

<a id="s6"></a>
## 6. Download and email services

Both services are built from helpers, so the **permissions come from the constructs**, not hand-written IAM:

**Download service**

1. The database security group accepts port 5432 from the download service.
2. The Lambda reads the database secret.
3. The Lambda reads the ebook object from S3 (`s3:GetObject*`, only that key).
4. The Lambda puts events on the bus.
5. API Gateway routes `/download` to the Lambda.

**Email service**

1. The same database access, from its own security group.
2. The Lambda puts events on the bus.
3. The Lambda sends email through SES (`ses:SendEmail`, `ses:SendRawEmail`). The book uses `*` for resources, which is wider than it should be.
4. A rule sends `book.requested` and `book.downloaded` from `downloadService` to the Lambda.
5. A **dead-letter queue** keeps failed events for inspection and retry.

> ✅ **Better:** the book's `resources=["*"]` for SES is broad. Restrict it to the verified identity once it exists.

<br>

---

<br>

<a id="s7"></a>
## 7. Observability

| Tool | What it shows | Set up by |
|------|---------------|-----------|
| CloudWatch Logs | Structured JSON logs with request ID and cold-start flag | AWS Lambda Powertools in the code |
| CloudWatch Metrics | Invocations, duration, errors | Default for Lambda |
| CloudWatch Alarms | Errors, latency, 4xx/5xx on API Gateway | `B1Alarm` (SNS topics from chapter 9) |
| X-Ray | Trace map across services and SQL segments | Powertools tracer |

The book's `B1Alarm` on Lambda errors fires when the error count is above 0 in 5 minutes. That is strict: one error sends a message to the team.

Lambda Insights can be added to the image for CPU and memory metrics. The book shows the `RUN` lines but the practice does not build them.

<br>

---

<br>

<a id="s8"></a>
## 8. Example: what was built and tested

The practice is one stack, `Microservices-sandbox`, with API Gateway, Aurora, the two services and the trigger rule.

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **10 passed** |
| HTTP API, custom domain `api.example.com`, access logs | passes |
| `ANY /download` and `ANY /download/{proxy+}` through a VPC link | passes |
| Aurora: encrypted, serverless v2, scales 0 to 1 ACU, engine 16.13 | passes |
| Database port: VPN CIDR inline, plus two service security groups | passes |
| Download Lambda is an image, with the book's environment variables | passes |
| Download Lambda can read the ebook, and cannot write it | passes |
| Email Lambda: SES send permission, dead-letter queue | passes |
| Trigger rule: `downloadService` with the two detail types | passes |
| Warm-up rule every 4 minutes | passes |
| **Error case:** min capacity 2 above max 1 | rejected at synth (`serverlessV2MaxCapacity must be greater than …`) |
| `cdk synth` (CLI) | rc 0 (Docker images staged, not built) |
| `cfn-lint` | rc 4: four W3005 warnings only |

**Docker:** `cdk synth` stages the image assets but does not build them, so no Docker daemon was needed. Building and pushing the images is a deploy-time step (not run).

**Placeholders:** the two `Dockerfile.lambda` files and the `code/api_handler.py` stubs stand in for the book's real service code, which lives in its repository. The VPC, subnets, KMS key, hosted zone, certificate and event bus are **fixed IDs** in `infra/constants.py`, imported with `from_*` methods. Nothing is looked up.

<br>

---

<br>

<a id="s9"></a>
## 9. Problems found in the book

| Problem | Where | What was done |
|---------|-------|---------------|
| Docstring defaults do not match the code: engine `VER_16_2` vs `VER_16_3`, max capacity `2` vs `1`, min `0.5` vs `0`, IOPS alarm `1000` vs `1500` | Code 16.8 | The practice uses the code's values and notes the mismatch |
| Engine `VER_16_3` is deprecated for new clusters | Code 16.8 | Changed to `VER_16_13` (cfn-lint W3690) |
| `credentials.secret_name` is used to pass the secret name | Code 16.9 and 16.10 | The practice reads `cluster.secret.secret_name` instead. The book's exact form was not checked against this CDK version. |
| `add_lambda_route` is described but not shown | Section 16.3.1 | Written from the description (two routes) |
| The `B1Bucket`, `B1Alarm` and Docker Lambda code are "in the repo" | Section 16.3.3 | Simplified versions written here |
| `B1ApiGateway` docstring lists a `log_retention` argument that the signature does not have | Code 16.5 and 16.6 | Not added |

<br>

---

<br>

<a id="s10"></a>
## 10. What was not run

- **No deploy.** No API, database, Lambda or bus exists.
- **No Docker build**, and no image pushed to ECR. The Dockerfiles are placeholders.
- **No real service code.** The handlers return a placeholder body.
- **No database access.** The VPN, the secret and the schema were not used.
- **No SES send**, no email, no link flow.
- **No observability check.** Logs, X-Ray traces and alarms were not seen.
- **Unverified:** that the book's `credentials.secret_name` form works in this CDK version.

> 👉 This is the chapter most likely to need changes on the first real deploy. Plan for a test run in a sandbox account.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**What makes a service a microservice?**
It owns its data, has one business job, and talks to other services through an API or events. If it reads another service's tables, it is not really separate.

**Why an HTTP API and not a REST API?**
It is cheaper, faster and built for Lambda. It also has native CORS support.

**How does an API Gateway reach a private Lambda?**
Through a VPC link, which connects the API to the private subnets.

**How do you keep a serverless database cheap?**
Aurora Serverless v2 can scale to 0 ACU when idle. The first request after a pause is slower, and open connections stop the pause.

**Why use a dead-letter queue on an event consumer?**
Failed events are kept, so you can see what went wrong and replay them after a fix.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
API GATEWAY
HTTP API, custom domain, TLS 1.2
VPC link to private subnets
access logs in JSON (CfnStage)
routes: /download and /download/{proxy+}

AURORA
serverless v2, min 0 / max 1 ACU
encrypted with the platform KMS key
secret generated in Secrets Manager
pauses when idle; open connections stop the pause

LAMBDA
container image, VPC, timeout 90 s
warm-up ping every 4 minutes
dead-letter queue on the email consumer

PERMISSIONS (from constructs)
DB ingress from each service SG (5432)
secret read, bucket read (key only), PutEvents
SES send (book uses * for resources)

EVENTS
downloadService -> book.requested, book.downloaded -> email

GOTCHAS
engine 16.3 deprecated (use 16.13)
book docstring defaults do not match the code
Docker assets are staged, not built, at synth

NOT RUN
deploy, Docker build, real code, DB, SES, logs and traces
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
