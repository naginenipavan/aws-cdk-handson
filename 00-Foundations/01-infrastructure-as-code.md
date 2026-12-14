<a id="top"></a>

# ☁️ 01 - Infrastructure as Code

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 1, book pages 1–17. Code repo: <https://github.com/Real-Life-IaC/ch-infrastructure-as-code>
> **Contents in the book:** 1.1 CloudFormation · 1.2 CDK (construct, stack, app, construct tree, dependencies, runtime context) · 1.3 CDK vs CloudFormation · 1.3.1 Declarative vs imperative
> **Status:** chapter read in full. Practice in [`practice/01-infrastructure-as-code`](practice/01-infrastructure-as-code) **built and checked locally** (`cfn-lint` + `cdk synth`). Nothing deployed (no AWS account used).

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [CloudFormation in one page](#s1) | Lesson |
| 2 | [CDK building blocks](#s2) | Lesson |
| 3 | [CDK vs CloudFormation](#s3) | Lesson |
| 4 | [Example: the same bucket in both](#s4) | Example |
| 5 | [Error paths](#s5) | Example |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. CloudFormation in one page

> **Infrastructure as Code (IaC)** = cloud resources described in files, versioned, reviewed and deployed the same way every time.

Clicking in the console does not scale. Copies drift apart, and a failed half-run leaves you guessing. **CloudFormation (Cfn)** is AWS's own IaC service. You upload a **template**, Cfn creates a **stack**, and it keeps the stack in line with the template.

| Term | Meaning |
|------|---------|
| **Template** | a YAML or JSON file that declares the resources |
| **Resource** | one AWS object, e.g. `AWS::S3::Bucket` |
| **Logical ID** | the resource's name inside the template (`MyBucket`) |
| **Physical ID** | the real name AWS gives it (the actual bucket name) |
| **Stack** | the live group of resources that one template creates and owns |

Cfn is **declarative**: you state the end state, and Cfn works out create, update or delete.

**Where it hurts:** no way to split a template into files, no loops or `if`, linking resources with `Ref` and `Fn::GetAtt` is clumsy, and the same bucket copied into two stacks means copy-paste.

<br>

---

<br>

<a id="s2"></a>
## 2. CDK building blocks

> **AWS CDK** = a Python (or TypeScript, Java, Go…) library that **generates** a Cfn template. It is an abstraction on top of Cfn, not a replacement.

The flow: your Python code → `cdk synth` → Cfn template → Cfn creates the resources.

| Piece | What it is |
|-------|-----------|
| **Construct** | the building block: one resource or a group of them. Has `scope`, `id`, and optional kwargs |
| **Stack** | a construct that is the **deployment unit**. Everything inside it deploys together |
| **App** | the **root** of the tree. Holds one or more stacks |
| **Construct tree** | App → Stack → constructs → sub-constructs. The path of ids makes each Logical ID unique |

**Three levels of constructs:**

| Level | What it is | Example |
|-------|-----------|---------|
| **L1** | 1:1 with a Cfn resource, name starts with `Cfn` | `CfnBucket` |
| **L2** | same resource plus defaults and helper methods | `s3.Bucket(..., encryption=...)`, `bucket.grant_read(role)` |
| **L3** | a pattern built from several L2 constructs | `BucketDeployment` (bucket + Lambda that uploads files) |

Use **L2 by default**, L1 only when you need a property L2 does not expose.

**Dependencies:** CDK infers them from references. You can force one with `node.add_dependency(...)`.

**Runtime context:** during synth CDK may **look up** values from your account (VPC ids, AZs, SSM parameters). It caches them in `cdk.context.json`.

> ⚠️ **Warning:** moving a construct to another scope, or renaming a parent `id`, **changes every Logical ID below it**. Cfn then deletes and recreates those resources.

> 💡 **Tip:** commit `cdk.context.json`. Without it, another machine or CI can get different answers from the same code.

<br>

---

<br>

<a id="s3"></a>
## 3. CDK vs CloudFormation

| Question | Plain Cfn | CDK |
|----------|-----------|-----|
| Language | YAML / JSON | Python, with loops, functions, classes |
| Encryption on a bucket | you write the SSE block | `encryption=s3.BucketEncryption.S3_MANAGED` |
| Give a role read access | write the IAM policy and `Fn::GetAtt` by hand | `bucket.grant_read(role)` |
| Reuse across stacks | copy-paste | import a class |
| Test | parse the template yourself | `aws_cdk.assertions` + pytest (chapter 3) |

> 📝 **Note:** the book calls CDK "declarative in spirit": you describe the desired state. Control flow only shapes the template, it does not run steps against AWS.

<br>

---

<br>

<a id="s4"></a>
## 4. Example: the same bucket in both

**What I built** ([`practice/01-infrastructure-as-code`](practice/01-infrastructure-as-code)):

- `cfn/bucket.yaml` (book Code 1.1): one bare bucket
- `cfn/bucket-complex.yaml` (book Code 1.2): bucket with encryption, public-access block, lifecycle rules, versioning, plus a Lambda role and policy
- `src/cdk_stack.py` (book Code 1.6): bucket in a CDK stack
- `src/cdk_complex_stack.py` (book Code 1.9): the same complex setup in CDK
- `app.py`: one app with both stacks

**Run (no AWS needed):**

```bash
cfn-lint cfn/bucket.yaml cfn/bucket-complex.yaml   # check the hand-written templates
cdk synth                                          # build the CFN templates in cdk.out/
```

**What I got:**

```
cfn-lint cfn/bucket.yaml             → no output, exit 0
cfn-lint cfn/bucket-complex.yaml     → no output, exit 0
cdk synth                            → Successfully synthesized: BasicStack, ComplexStack
```

**Size comparison** (line counts):

| Version | Lines |
|---------|-------|
| Hand-written complex CFN YAML (Code 1.2) | 65 |
| Python CDK stack (Code 1.9) | 51 |
| YAML that `cdk synth` generates for the same stack | 183 |

The Python is shorter than the YAML you would write, but the **generated** template is about 3× longer. CDK fills in defaults and helper resources you never typed. That is the trade: less to read in code, more in the output.

**Resources in the basic stack** (`BasicStack`, book Code 1.6). This is more than the book's Code 1.7 shows:

| Logical ID | Type | Why it is there |
|-----------|------|-----------------|
| `MyBucketF68F3FF0` | `AWS::S3::Bucket` | the bucket (`DeletionPolicy: Delete`) |
| `MyBucketPolicy…` | `AWS::S3::BucketPolicy` | from `auto_delete_objects=True` |
| `MyBucketAutoDelete…` | `Custom::S3AutoDeleteObjects` | empties the bucket on destroy |
| `CustomS3AutoDelete…Role…` | `AWS::IAM::Role` | role for that custom resource |
| `CustomS3AutoDelete…Handler…` | `AWS::Lambda::Function` | the Lambda behind it |

> ⚠️ **Warning:** the book's Code 1.7 shows `DeletionPolicy: Retain` and a logical id `mybucket15D133BF`. Those come from a stack **without** `removal_policy=DESTROY`. With Code 1.6 as written, you get `Delete` and `MyBucketF68F3FF0`. The book's text and listings disagree here, so read your own `cdk synth` output, not the listing.

<br>

---

<br>

<a id="s5"></a>
## 5. Error paths

I tested three bad inputs on purpose:

**a) A bad `!Ref` in a template (cfn-lint catches it, no AWS call):**

```
E1020 'NoSuchThing' is not one of ['MyBucket', 'AWS::AccountId', 'AWS::NoValue', ...]
broken.yaml:5:7
```

Exit code 2. Run `cfn-lint` in CI so these never reach a deploy.

**b) An empty construct id:**

```
RuntimeError: Only root constructs may have an empty ID
```

**c) A slash in a construct id:** this does **not** fail. CDK strips it and adds a hash:

```
s3.Bucket(stack, "My/Bucket")  →  logical id  MyBucket444E92BA
```

> 💡 **Tip:** do not rely on the slash rule. Use plain alphanumeric ids so the Logical ID is readable.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
CLOUDFORMATION
Template     YAML/JSON file declaring Resources
Stack        live group of resources from one template
Logical ID   name inside the template (MyBucket)
Ref / GetAtt link resources (clumsy in YAML)

CDK
Construct    building block: scope, id, kwargs
Stack        deployment unit
App          root of the construct tree
L1 / L2 / L3 Cfn-mirror / with defaults / pattern
synth        code -> Cfn template (cdk.out/)

RULES OF THUMB
L2 first; L1 only when needed
Renaming a parent id or moving a construct = resource replaced
Commit cdk.context.json
Run cfn-lint or cdk synth before deploy
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
