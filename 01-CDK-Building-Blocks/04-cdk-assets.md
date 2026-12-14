<a id="top"></a>

# 📦 04 - CDK Assets

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 4, book pages 37–48. Code repo: <https://github.com/Real-Life-IaC/ch-cdk-assets>
> **Contents in the book:** 4.1 Bootstrapping (4.1.1 least privileges) · 4.2 S3 assets (file, directory, attributes, Lambda from a local folder) · 4.3 Docker image assets (ECR, Lambda from an image)
> **Status:** chapter read in full. Practice in [`practice/04-cdk-assets`](practice/04-cdk-assets) **run through `cdk synth`**: all three stacks synthesize, assets are staged, and a missing-path error is checked. **Not run:** bootstrap, deploy, Docker build and push (no AWS account used). The book's `.png` asset is replaced by a `.txt` file.

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [What an asset is](#s1) | Lesson |
| 2 | [Bootstrapping](#s2) | Lesson |
| 3 | [Least-privilege deploy role](#s3) | Lesson |
| 4 | [S3 assets and Lambda from a folder](#s4) | Lesson |
| 5 | [Docker image assets and Lambda from an image](#s5) | Lesson |
| 6 | [Example: synth all three asset types](#s6) | Example |
| 7 | [Error path: a missing asset folder](#s7) | Example |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. What an asset is

> **CDK asset** = a **local file, folder or Docker image** that CDK uploads during deploy, so your app code and infrastructure live in one repo.

| Type | Source | Where it goes |
|------|--------|---------------|
| **S3 asset** | a file or a folder (folder is zipped) | the bootstrap **S3** bucket |
| **Docker image asset** | a folder with a `Dockerfile` | the bootstrap **ECR** repository |

You do not pick the bucket or repository. The bootstrap process creates them.

<br>

---

<br>

<a id="s2"></a>
## 2. Bootstrapping

> **Bootstrapping** = a one-time CloudFormation stack per account and region that creates the S3 bucket, ECR repo and roles CDK needs for assets.

```bash
cdk bootstrap aws://ACCOUNT-NUMBER/REGION --profile <profile>
```

- Each **account + region** is separate. Bootstrap every one you deploy to.
- Run it again to upgrade. The book suggests about once a year.
- For LocalStack, bootstrap with the `localstack` profile too (`cdklocal bootstrap aws://000000000000/us-east-1`).

> ⚠️ **Warning:** without bootstrapping, any stack with assets fails at deploy time, not at synth time. Synth still works, so a green `cdk synth` does not prove bootstrap is done.

<br>

---

<br>

<a id="s3"></a>
## 3. Least-privilege deploy role

By default the bootstrap deploy role gets **`AdministratorAccess`**. The book's fix is **top-down**: start broad, then **deny** the dangerous actions.

```bash
aws iam create-policy --policy-name CdkDeploymentPolicy \
  --policy-document file://bootstrap/bootstrap_policy.json

cdk bootstrap aws://ACCOUNT-NUMBER/REGION \
  --cloudformation-execution-policies arn:aws:iam::ACCOUNT-NUMBER:policy/CdkDeploymentPolicy
```

The policy in [`bootstrap_policy.json`](practice/04-cdk-assets/bootstrap/bootstrap_policy.json) has:

| Statement | Effect | Actions |
|-----------|--------|---------|
| 1 | Allow `*` on `*` | everything |
| 2 | **Deny** | 31 actions: RDS and DynamoDB data and snapshot actions, EC2 snapshot and key-pair actions, SSO directory user/group changes |

> 📝 **Note:** a `Deny` always beats an `Allow`, so this keeps the broad role but removes the risky actions. I checked only that the file is valid JSON (`python -m json.tool`), and that it has 1 Allow and 31 Deny actions. **I did not create the policy or bootstrap an account.**

<br>

---

<br>

<a id="s4"></a>
## 4. S3 assets and Lambda from a folder

**A file or folder asset** (book Code 4.2):

```python
s3_assets.Asset(scope=self, id="FileAsset", path="assets/hello.txt")

s3_asset = s3_assets.Asset(
    scope=self, id="DirectoryAsset",
    path="assets/static_site/", exclude=["*.md"],
)
```

- A **folder** is zipped. A **single file** is uploaded as is.
- `exclude=[...]` drops files by pattern.
- Attributes like `s3_bucket_name`, `s3_object_key` and `is_zip_archive` can be output or passed to other resources. `asset.grant_read(role)` gives read access.

**Lambda from a folder** (book Code 4.4): `_lambda.Code.from_asset(path="...")` does the zipping and upload for you.

> ⚠️ **Warning:** Lambda zip packages are limited to **50 MB zipped / 250 MB unzipped**. Big dependencies, or code that only runs on your OS, are the usual problems. The book prefers a **Docker image** for Lambda (next section).

<br>

---

<br>

<a id="s5"></a>
## 5. Docker image assets and Lambda from an image

A **Docker image asset** = CDK builds the image from a `Dockerfile` and pushes it to ECR during deploy.

```python
ecr_asset = ecr_assets.DockerImageAsset(scope=self, id="EcrAsset", directory="assets/lambda_docker")
```

For a Lambda:

```python
_lambda.DockerImageFunction(
    scope=self, id="MyFunction",
    code=_lambda.DockerImageCode.from_image_asset(directory="assets/lambda_docker/"),
)
```

Advantages: you own the runtime, and the same image runs on your laptop and in AWS. The book's Lambda `Dockerfile` installs dependencies and copies only the files the handler needs.

> 💡 **Tip:** with a Docker-image Lambda you can no longer edit the code in the AWS console. That is fine, because the console should not be the source of truth anyway.

> ⚠️ **Warning:** `cdk synth` does **not** build the image. It only copies the build context into `cdk.out`. The real build and push happen at `cdk deploy`. Docker must be running then.

<br>

---

<br>

<a id="s6"></a>
## 6. Example: synth all three asset types

**What I built** ([`practice/04-cdk-assets`](practice/04-cdk-assets)):

| File | Shows |
|------|-------|
| `src/stack.py` (`AssetsStack`) | file asset, folder asset with `exclude`, attributes, role grant, ECR image asset |
| `src/stack_s3_lambda.py` (`S3LambdaStack`) | Lambda code from a folder |
| `src/stack_docker_lambda.py` (`DockerLambdaStack`) | Lambda from a Docker image |
| `assets/` | `hello.txt`, `static_site/` (with a `notes.md` to test the exclude), `lambda_s3/`, `lambda_docker/` (`Dockerfile`, `handler.py`, `greeting.py`) |
| `bootstrap/bootstrap_policy.json` | the Deny policy from section 3 |

**Run:**

```bash
cdk ls
cdk synth                    # writes cdk.out/ (git-ignored)
```

**What I got:**

```
Successfully synthesized to cdk.out   (exit 0)
Supply a stack id (AssetsStack, S3LambdaStack, DockerLambdaStack) to display its template.
```

Staged assets in `cdk.out/`:

| Asset | What is inside | Check |
|-------|----------------|-------|
| folder `static_site` | `index.html` only | `notes.md` **excluded** ✅ |
| file `hello.txt` | the file as is | single file, not zipped ✅ |
| Lambda folder `lambda_s3` | `handler.py` | zipped at deploy time |
| Docker context `lambda_docker` | `Dockerfile`, `handler.py`, `greeting.py` | staged, **not built** ✅ |

Attribute outputs from the template (`AssetsStack`):

```
AssetBucketName   cdk-hnb659fds-assets-${AWS::AccountId}-${AWS::Region}
AssetKey          004ee53f….zip
AssetIsZipArchive True
AssetImageUri     ${AWS::AccountId}.dkr.ecr…/cdk-hnb659fds-container-assets-…
```

The `hnb659fds` part is the **default bootstrap qualifier**. It appears even before you bootstrap, because it is just a name.

> 📝 **Note:** the book's asset is `assets/s3_assets.png`. I used a text file so the example stays plain text. The attribute and grant code is the same.

**Not run:** `cdk bootstrap`, `cdk deploy`, `docker build` and the ECR push. Each needs an AWS account (and Docker for the image).

<br>

---

<br>

<a id="s7"></a>
## 7. Error path: a missing asset folder

I copied the example to scratch and deleted `assets/static_site/`. Then `cdk synth` fails:

```
RuntimeError: Cannot find asset at .../assets/static_site
Subprocess exited with error 1
```

Synth stops at the first bad asset. **Fix:** the path is relative to where you run `cdk` (the project root), so check the working directory first.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
ASSET TYPES
S3 asset         file or folder (folder zipped) -> bootstrap S3 bucket
Docker asset     folder with Dockerfile -> bootstrap ECR repo

BOOTSTRAP (once per account + region)
cdk bootstrap aws://ACCOUNT/REGION --profile P
--cloudformation-execution-policies <arn>   least privilege

LEAST PRIVILEGE (top-down)
Allow *            then Deny the risky actions
check: python -m json.tool policy.json

CODE
assets.Asset(scope, id, path=..., exclude=["*.md"])
asset.grant_read(role)
Code.from_asset(path=...)              Lambda from folder
DockerImageCode.from_image_asset(...)  Lambda from image

LIMITS AND GOTCHAS
Lambda zip: 50 MB zipped / 250 MB unzipped
synth does not build Docker images; deploy does
missing asset path = synth error
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
