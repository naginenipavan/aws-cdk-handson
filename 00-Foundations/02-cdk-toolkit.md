<a id="top"></a>

# 🧰 02 - AWS CDK Toolkit (CLI)

> **Source:** *Real-Life Infrastructure as Code with AWS CDK* (André Sionek, 2025), chapter 2, book pages 18–24.
> **Contents in the book:** 2.1 Requirements · 2.2 Installation · 2.3 Usage (`cdk init`, manual project, `synth`, `deploy`, update, `destroy`)
> **Status:** chapter read in full. Practice in [`practice/02-cdk-toolkit`](practice/02-cdk-toolkit) **run locally**: `cdk ls`, `cdk synth`, and a no-credentials `cdk deploy` (error path). **Not run:** a real deploy, update, `cdk diff`, `destroy`, and the Poetry project steps (Poetry not installed).

## 📑 Table of Contents

| # | Section | Type |
|---|---------|------|
| 1 | [Two packages, not one](#s1) | Lesson |
| 2 | [Install and check the CLI](#s2) | Lesson |
| 3 | [Create a project: `cdk init` vs manual](#s3) | Lesson |
| 4 | [Synth, deploy, update, destroy](#s4) | Lesson |
| 5 | [Example: a one-stack app, run locally](#s5) | Example |
| 6 | [Error path: deploy with no credentials](#s6) | Example |
| — | [Cheat sheet](#cheat-sheet) | Cheat sheet |

<br>

---

<br>

<a id="s1"></a>
## 1. Two packages, not one

> **CDK Toolkit** = the `cdk` command. It runs your app, synthesizes, deploys and destroys stacks.

You need **two** packages:

| Package | Installed with | What it is |
|---------|---------------|-----------|
| `aws-cdk` | `npm install -g aws-cdk` | the `cdk` CLI (Node.js) |
| `aws-cdk-lib` | `pip install aws-cdk-lib` | the Python classes you write stacks with |

> 📝 **Note:** Python CDK still needs Node.js, because the CLI and the core engine run on it.

> 📝 **Note:** the two version numbers are **different lines**. On my machine `cdk --version` said `2.1150.0` and `aws-cdk-lib` was `2.279.0`. Do not compare them.

<br>

---

<br>

<a id="s2"></a>
## 2. Install and check the CLI

```bash
npm install -g aws-cdk     # CLI
cdk --version              # confirm it works
cdk --help                 # full command list
```

Update the same way (rerun the `npm` line) whenever the CLI tells you a newer version exists.

Requirements from the book: Node.js 14.15+ (it used 20 LTS), Python 3.7+ (it used 3.11), and AWS credentials. My machine had Node 24, Python 3.13 and Docker. I did not need Docker for this chapter.

> 💡 **Tip:** on Windows, use WSL. The book's examples were only tested on Unix-like systems.

<br>

---

<br>

<a id="s3"></a>
## 3. Create a project: `cdk init` vs manual

**Option A: `cdk init` (quickest, uses venv + pip):**

```bash
mkdir iac && cd iac
cdk init app --language=python
source .venv/bin/activate
python -m pip install -r requirements.txt
```

I ran it with `--generate-only` (no venv or pip install). It produced:

```
app.py  cdk.json  requirements.txt  requirements-dev.txt  README.md  .gitignore  source.bat
init_demo/__init__.py   init_demo/init_demo_stack.py
tests/__init__.py   tests/unit/__init__.py   tests/unit/test_init_demo_stack.py
```

> ⚠️ **Warning:** this layout is **not** the book's. The book puts the stack in `iac/cdk_stack.py`. `cdk init` names the folder after your project (`init_demo/`) and adds tests and dev files. Both work. Pick one and keep it.

**Option B: manual with Poetry** (the book's choice, so you can pin dependencies with a lock file):

```bash
poetry new iac --name src
cd iac
poetry config --local virtualenvs.in-project true
poetry add aws-cdk-lib
poetry shell
```

Then add `cdk.json` with `{"app": "poetry run python app.py"}` and write `app.py` and `src/cdk_stack.py`. **Not run** here: Poetry is not installed on my machine.

<br>

---

<br>

<a id="s4"></a>
## 4. Synth, deploy, update, destroy

| Command | What it does |
|---------|-------------|
| `cdk ls` | list the stacks in the app |
| `cdk synth` | run the app and write the Cfn template(s) to `cdk.out/` |
| `cdk diff` | compare your code with what is deployed |
| `cdk deploy` | synth + create or update the stack in AWS |
| `cdk destroy` | delete the stack and its resources |

Flags worth knowing:

| Flag | Use |
|------|-----|
| `--profile <name>` | pick the AWS profile (the account you deploy to) |
| `--no-rollbacks` | keep failed resources so you can inspect them, while developing |
| `--output <dir>` | write `cdk.out` somewhere else |

**How updates behave:**

- Re-running `cdk deploy` updates the stack in place.
- Renaming a resource's Logical ID makes Cfn **delete and recreate** it. With `removal_policy=DESTROY` the old one is deleted. Without it, the old one is left orphaned.
- Stateful resources (databases) keep the safeguard by default.

> ⚠️ **Warning:** always `cdk destroy` practice stacks. Even free-tier resources can be charged later.

<br>

---

<br>

<a id="s5"></a>
## 5. Example: a one-stack app, run locally

**What I built** ([`practice/02-cdk-toolkit`](practice/02-cdk-toolkit)): `app.py` runs one stack named `MyStack`; `src/cdk_stack.py` is book Code 1.6 (a bucket with `DESTROY` and `auto_delete_objects`).

**Run:**

```bash
cdk ls                              # list stacks
cdk synth                           # generate the template in cdk.out/ (git-ignored)
```

**What I got:**

```
$ cdk ls
MyStack

$ cdk synth --output <scratch>/synth-02    → exit 0
MyStack.template.json (plus MyStack.assets.json, MyStack.metadata.json, manifest.json…)
```

> 📝 **Note:** the book's `cdk synth` prints YAML to the terminal. My run used `-q` and wrote JSON to disk, so the output looked different. Both are the same template.

<br>

---

<br>

<a id="s6"></a>
## 6. Error path: deploy with no credentials

I ran `cdk deploy` with AWS profile and credential files pointed at nothing, so CDK cannot find an account. This is safe and shows the error:

```bash
env -u AWS_PROFILE AWS_CONFIG_FILE=/dev/null AWS_SHARED_CREDENTIALS_FILE=/dev/null \
  cdk deploy --require-approval never
```

**What I got:**

```
✨  Synthesis time: 1.02s
Unable to resolve AWS account to use. It must be either configured when you define your CDK Stack, or through the environment
```

The synth step passed, so the code is fine. Only the account is missing. Fix it with `aws sso login` and `--profile`.

> ⚠️ **Not run:** a second attempt of the same deploy command was blocked by the auto-mode safety check, so I did not retry it. `cdk diff`, a real deploy, update and `destroy` are also **not run**, because they need an AWS account.

<br>

---

<br>

<a id="cheat-sheet"></a>
## ⚡ Cheat sheet

```
INSTALL
npm install -g aws-cdk        CLI (cdk)
pip install aws-cdk-lib       Python classes
cdk --version / cdk --help

NEW PROJECT
cdk init app --language=python     quick, venv + pip
poetry new iac --name src          manual, pinned deps

COMMANDS
cdk ls                  list stacks
cdk synth               code -> Cfn template (cdk.out/)
cdk diff                code vs deployed
cdk deploy --profile P  synth + create/update
cdk destroy --profile P delete stack

USEFUL FLAGS
--output DIR            put cdk.out elsewhere
--no-rollbacks          keep failed resources (dev only)
--require-approval never  skip the change prompt (CI)

REMEMBER
Two packages: npm (cli) + pip (lib)
Wrong or missing account = "Unable to resolve AWS account"
Renamed Logical ID = resource replaced
```

<br>

[↑ Back to top](#top) · [⬅ Section index](README.md)
