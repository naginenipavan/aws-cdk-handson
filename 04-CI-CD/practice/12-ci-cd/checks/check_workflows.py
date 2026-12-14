"""
Offline checks for the GitHub Actions files (stands in for actionlint, which is not installed here).

Checks:
- every workflow has `on` and `jobs`; every job has `runs-on` or `uses`, and `steps`
- every `needs:` names a job that exists
- every local `uses: ./path` points to a folder with an action.yaml
- composite actions give every `run:` step a `shell:`
- deploy jobs declare an `environment`
Exit code 0 = all good, 1 = at least one problem.
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text())
    # PyYAML reads the bare key `on` as boolean True; put it back as "on"
    if True in data:
        data["on"] = data.pop(True)
    return data


def check_workflow(path: Path, errors: list[str]) -> None:
    wf = load(path)
    if "on" not in wf or "jobs" not in wf:
        errors.append(f"{path}: missing 'on' or 'jobs'")
        return
    jobs = wf["jobs"]
    for name, job in jobs.items():
        if "runs-on" not in job and "uses" not in job:
            errors.append(f"{path}: job '{name}' has no runs-on")
        if "steps" not in job and "uses" not in job:
            errors.append(f"{path}: job '{name}' has no steps")
        for dep in job.get("needs", []) if isinstance(job.get("needs", []), list) else [job["needs"]]:
            if dep not in jobs:
                errors.append(f"{path}: job '{name}' needs unknown job '{dep}'")
        for step in job.get("steps", []):
            uses = step.get("uses", "")
            if uses.startswith("./"):
                if not (ROOT / uses / "action.yaml").exists():
                    errors.append(f"{path}: job '{name}' uses missing local action '{uses}'")
    if path.name == "deploy.yaml":
        for name, job in jobs.items():
            if name.startswith("deploy-") and "environment" not in job:
                errors.append(f"{path}: deploy job '{name}' has no environment")


def check_composite(path: Path, errors: list[str]) -> None:
    action = load(path)
    runs = action.get("runs", {})
    if runs.get("using") != "composite":
        return
    for i, step in enumerate(runs.get("steps", []), start=1):
        if "run" in step and "shell" not in step:
            errors.append(f"{path}: composite step {i} ('{step.get('name', '?')}') has run: but no shell:")


def main() -> int:
    errors: list[str] = []
    workflows = sorted((ROOT / ".github/workflows").glob("*.y*ml"))
    actions = sorted((ROOT / ".github/actions").glob("*/action.y*ml"))
    for wf in workflows:
        check_workflow(wf, errors)
    for act in actions:
        check_composite(act, errors)
    print(f"checked {len(workflows)} workflow(s) and {len(actions)} action(s)")
    for e in errors:
        print("ERROR", e)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
