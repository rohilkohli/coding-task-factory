"""The whole factory in one command.

For each repository it runs, in order:

  generate   every task kind in the plan below (the batch in tasks/generated)
  patches    every reference patch applies and reproduces the reference files
  harbor     Harbor's oracle agent scores 1 and the no-op agent 0 on every task
  redteam    every generic reward hack scores 0 on every task's grader
  repro      regenerating with the same seed gives byte-identical tasks
  report     the rigor certificate (RIGOR.md), the validation matrix and the
             funnel / diversity report (tasks/generated/REPORT.md)

Usage:
  python3 factory/pipeline.py --repo click                 # everything for click
  python3 factory/pipeline.py --repo all --steps generate,patches,report
  python3 factory/pipeline.py --repo zod --steps harbor,redteam
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

# (strategy, count, extra arguments): the plan behind tasks/generated, seed 1
COMMON = [
    ("bug-injection", 3, []), ("function-removal", 3, []),
    ("multi-bug", 2, ["--bugs", "2"]), ("multi-bug", 1, ["--bugs", "3"]),
    ("test-writing", 3, []),
    ("bug-injection", 3, ["--issue"]), ("multi-bug", 2, ["--bugs", "2", "--issue"]),
    ("multi-bug", 1, ["--bugs", "3", "--issue"]),
]
ZOD = [  # zod's suite is slower: fewer tasks per kind and 4 sampled wrong fixes
    ("bug-injection", 2, ["--adversarial", "4"]), ("function-removal", 2, ["--adversarial", "4"]),
    ("multi-bug", 1, ["--bugs", "2", "--adversarial", "4"]), ("test-writing", 3, ["--adversarial", "4"]),
    ("bug-injection", 2, ["--adversarial", "4", "--issue"]),
    ("multi-bug", 1, ["--bugs", "2", "--adversarial", "4", "--issue"]),
]
PLAN = {"click": COMMON, "jsoncpp": COMMON, "zod": ZOD}
STEPS = ("generate", "patches", "harbor", "redteam", "repro", "report")


def run(label: str, cmd: list[str]) -> bool:
    started = time.time()
    print(f"[..] {label}", flush=True)
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    tail = [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()][-1:] or [""]
    print(f"[{'OK' if proc.returncode == 0 else 'FAIL'}] {label} ({time.time() - started:.0f}s) {tail[0][:150]}",
          flush=True)
    return proc.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default="all", choices=["all", *PLAN])
    ap.add_argument("--steps", default=",".join(STEPS), help=f"comma-separated subset of {', '.join(STEPS)}")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    steps = [s.strip() for s in args.steps.split(",") if s.strip()]
    unknown = set(steps) - set(STEPS)
    if unknown:
        ap.error(f"unknown steps: {', '.join(sorted(unknown))}")
    repos = list(PLAN) if args.repo == "all" else [args.repo]
    ok = True
    for repo in repos:
        for strategy, count, extra in PLAN[repo] if "generate" in steps else []:
            ok &= run(f"generate {repo} {strategy} {' '.join(extra)}".strip(),
                      [PY, "factory/generate.py", "--repo", repo, "--strategy", strategy, "--count", str(count),
                       "--seed", str(args.seed), *extra])
    if "patches" in steps:
        ok &= run("reference patches", [PY, "factory/solution_diff.py"])
    for repo in repos:
        if "harbor" in steps:
            ok &= run(f"harbor oracle/no-op {repo}", [PY, "factory/harbor_check.py", f"tasks/generated/{repo}"])
        if "redteam" in steps:
            ok &= run(f"red team {repo}", [PY, "factory/redteam.py", f"tasks/generated/{repo}"])
        for strategy, count, extra in PLAN[repo] if "repro" in steps else []:
            ok &= run(f"repro {repo} {strategy} {' '.join(extra)}".strip(),
                      [PY, "factory/repro_check.py", "--repo", repo, "--strategy", strategy, "--count", str(count),
                       "--seed", str(args.seed), *extra])
    if "report" in steps:
        ok &= run("rigor certificate and validation matrix", [PY, "factory/certify.py"])
        with open(ROOT / "tasks" / "generated" / "REPORT.md", "w") as fh:
            ok &= subprocess.run([PY, "factory/report.py"], cwd=ROOT, stdout=fh).returncode == 0
        print("[OK] report: tasks/generated/REPORT.md, RIGOR.md, validation/MATRIX.md")
    print("-> all steps passed" if ok else "-> some steps failed (see above)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
