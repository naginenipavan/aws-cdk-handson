<a id="top"></a>

# 🌐 13 - React Frontend on S3 and CloudFront

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 13, book pages 188–200. Code repo: <https://github.com/Real-Life-IaC/ch-react-frontend>
> **Priority:** medium. It is the simplest construct in the book, and the same pattern (private bucket + CloudFront + DNS) comes back in later chapters.
> **Running example:** the book's marketing site for the eBook, served from `example.com` in this note.
> **Status:** chapter read in full. Practice in [`practice/13-react-frontend`](practice/13-react-frontend): synth and 8 tests **pass**, cfn-lint has only warnings. **Not run:** any deploy, the React build itself (replaced with a placeholder page), and the live domain.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [What a static site needs](#s1) | Lesson |
| 2 | [The S3 bucket](#s2) | Lesson |
| 3 | [CloudFront in front of the bucket](#s3) | Lesson |
| 4 | [DNS and the deployment](#s4) | Lesson |
| 5 | [Importing platform values](#s5) | Lesson |
| 6 | [Example: what was built and tested](#s6) | Example |
| 7 | [Problems found in the book](#s7) | Lesson |
| 8 | [What was not run](#s8) | Lesson |
| — | [Interview lines](#say-this) · [Cheat sheet](#cheat-sheet) | |

<br>

---

<br>

<a id="s1"></a>
## 1. What a static site needs

> **Static site** = files (HTML, JS, CSS) that a browser downloads as they are. No server runs code.

A static site needs three things: storage for the files, a CDN to serve them fast over HTTPS, and a DNS record that points the domain at the CDN.

```mermaid
flowchart LR
    U[Visitor] --> R53[Route 53 record]
    R53 --> CF[CloudFront + TLS]
    CF -->|OAI only| S3[(Private S3 bucket)]
    D[npm run build output] -->|BucketDeployment| S3
```

> 👉 The bucket is never public. Only CloudFront can read it.

<br>

---

<br>

<a id="s2"></a>
## 2. The S3 bucket

The book's `B1StaticSite` construct creates one bucket with these settings:

| Setting | Value | Why |
|---------|-------|-----|
| Public access | Block all | Visitors reach files only through CloudFront |
| Encryption | S3-managed | Default protection at rest |
| Versioning | On | Lets you roll back a bad upload |
| Ownership | Bucket owner enforced | Turns off object ACLs |
| Access logs | Shared log bucket | Audit trail (from chapter 9) |
| Removal policy | `RETAIN` | A `cdk destroy` does not delete the site |

> ⚠️ **Pitfall:** a bucket with `RETAIN` keeps its objects after the stack is deleted. You pay for them until you empty it yourself.

<br>

---

<br>

<a id="s3"></a>
## 3. CloudFront in front of the bucket

> **OAI** (origin access identity) = a CloudFront identity that the bucket policy trusts. It is the older form of what AWS now calls origin access control (OAC).

The distribution in the book:

- **TLS 1.2 minimum** on the viewer side.
- **Error responses:** 403 and 404 both return `/index.html` with status 200. This is what lets a single-page app handle its own routes.
- **WAF ACL** attached only in production (the book imports it from SSM).
- **Logging** to the shared access-logs bucket.

> ✅ **Better:** the book's 403/404 rewrite hides real "not found" errors from search engines. For a site with real 404 pages, return the error page instead.

<br>

---

<br>

<a id="s4"></a>
## 4. DNS and the deployment

Two records point the domain at the distribution: an **A alias** for the apex (`example.com`) and a **CNAME** for `www`.

The upload runs as a `BucketDeployment`:

```python
s3deploy.BucketDeployment(
    scope=self, id="BucketDeployment",
    sources=[s3deploy.Source.asset(asset_path)],   # the build output
    destination_bucket=self.bucket,
    distribution=self.distribution,
    distribution_paths=["/*"],   # invalidate the cache after upload
    prune=True,                  # delete files that are no longer in the build
)
```

> 👉 `prune=True` removes old hashed JavaScript files. Without it, the bucket keeps growing with every build.

<br>

---

<br>

<a id="s5"></a>
## 5. Importing platform values

The book does not pass the hosted zone, certificate, WAF ACL or log bucket in. It reads them from **SSM parameters** that earlier chapters wrote:

| Value | SSM parameter (from the book) |
|-------|-------------------------------|
| Hosted zone | `/platform/dns/{domain}/{type}-hosted-zone/id` and `/name` |
| Certificate | `/platform/dns/{domain}/{type}-hosted-zone/certificate/arn` |
| Log bucket | `/platform/access-logs/bucket/arn` |
| WAF ACL | `/firewall/cloudfront-web-acl/arn` (production only) |

The book also reads the **stage** with `value_from_lookup`. A lookup needs a real account at synth time. The practice replaces it with fixed values in `infra/constants.py`.

> 👉 SSM parameters are how stacks share values across accounts without a hard-coded ID.

<br>

---

<br>

<a id="s6"></a>
## 6. Example: what was built and tested

The practice builds two stacks, `StaticSite-production` (with WAF) and `StaticSite-sandbox` (without).

| Check | Result |
|-------|--------|
| Unit tests (`pytest`) | **8 passed** |
| Bucket is private, versioned, with the public-access block | passes |
| Bucket policy allows only the CloudFront identity to read | passes |
| TLS 1.2 minimum, redirect to HTTPS | passes |
| WAF attached in production only | passes |
| 403 and 404 rewritten to `/index.html` | passes |
| Apex and `www` records | passes |
| Missing build folder (`site/does-not-exist`) | **error case:** `Cannot find asset at …`, raised at synth |
| `cdk synth` (CLI) | rc 0 |
| `cfn-lint` | rc 4: warnings only (W3005, dependency already enforced) |

The build step is replaced by `site/out/index.html` and `404.html`, placeholders for the output of `npm run build`.

<br>

---

<br>

<a id="s7"></a>
## 7. Problems found in the book

| Problem | What was done |
|---------|---------------|
| The book's build path is `./app/dist` in one listing and `./out` in the text | The practice uses `site/out` and the note follows the text. Check your React project's build output folder before you deploy. |
| `value_from_lookup` for the stage needs an account at synth time | Replaced with a fixed value (`constants.py`). |
| The React app is not in the chapter text | Not built. A placeholder page stands in for `npm run build`. |

<br>

---

<br>

<a id="s8"></a>
## 8. What was not run

- **No deploy.** The bucket, distribution and DNS records were never created.
- **No React build.** The app code is in the book's repository, not in the chapter.
- **No live check** of the domain, the certificate, the WAF rules or the cache invalidation.
- **Unverified:** that the 403/404 rewrite behaves as the book describes for a real SPA route. That needs a browser test after a deploy.

> 👉 Everything above was checked by synthesis and tests. Deploy and browser checks are still open.

<br>

---

<br>

<a id="say-this"></a>
## 🎯 Interview lines ("Say this")

**How do you host a static site on AWS?**
A private S3 bucket behind a CloudFront distribution, with a Route 53 alias record pointing at it.

**Why not make the bucket public?**
Public buckets leak files and skip the CDN, the TLS settings and the WAF. CloudFront is the only reader.

**How do you deploy the build output?**
A `BucketDeployment` uploads the files and invalidates the CloudFront cache. `prune` removes files that the new build no longer has.

**How does a stack get the hosted zone or certificate from another stack?**
It reads SSM parameters that the platform stack wrote, so there is no hard-coded ID.

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
BUCKET
private, versioned, S3-managed encryption, RETAIN
read only by the CloudFront OAI

CLOUDFRONT
TLS 1.2 minimum, redirect to HTTPS
403 and 404 -> /index.html (SPA routing)
WAF only in production

DNS
A alias for the apex, CNAME for www

DEPLOY
BucketDeployment(sources, destination, distribution_paths=["/*"], prune=True)

GOTCHAS
RETAIN keeps the objects after destroy
value_from_lookup needs an account at synth time
the book's build path differs between listing and text

NOT RUN
deploy, React build, live domain, browser check
```

<br>

[⬆ Back to top](#top) · [⬅ Section index](README.md)
