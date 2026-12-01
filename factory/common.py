"""Shared helpers for factory validation scripts.

Conventions every factory task follows:
  * environment/vendor/app-base.tar.(gz|br)  repository snapshot, prefix "app/",
                                              with the feature removed
  * solution/files/                           files the reference solution
                                              writes, relative to /app
  * solution/solution.diff                    the same reference solution as a
                                              patch against the agent's /app
  * task.toml artifacts[*].source             the only paths copied from the
                                              agent sandbox into the verifier
  * tests/test.sh                             writes /logs/verifier/results.json
                                              ({test id: status}) and reward.json
"""

from __future__ import annotations

import difflib
import io
import json
import shutil
import subprocess
import tarfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def task_config(task: Path) -> dict:
    return tomllib.loads((task / "task.toml").read_text())


def artifact_sources(task: Path) -> list[str]:
    """Container paths of the agent's work that the verifier receives (e.g. /app/src)."""
    return [e["source"] if isinstance(e, dict) else e for e in task_config(task)["artifacts"]]


def artifact_rel_paths(task: Path) -> list[Path]:
    return [Path(src).relative_to("/app") for src in artifact_sources(task)]


def file_diff(before: str | None, after: str | None, rel: str) -> str:
    """Unified diff of one file, applicable with `git apply` / `patch -p1`.

    None means the file does not exist on that side (new or deleted file).
    A missing final newline is marked the way diff/git expect."""
    lines = difflib.unified_diff((before or "").splitlines(keepends=True), (after or "").splitlines(keepends=True),
                                 "/dev/null" if before is None else f"a/{rel}",
                                 "/dev/null" if after is None else f"b/{rel}")
    return "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in lines)


SOLUTION_DIFF_HEADER = ("# Reference solution as a patch: apply from /app with `git apply solution/solution.diff`\n"
                        "# (or `patch -p1`). It turns the code the agent receives into the reference code.\n")


# Grader hardening against reward hacking (see factory/redteam.py and
# factory/templates/common/integrity.*): canary tests planted before the run,
# test-file hashes and process cleanup around it, and a final verdict.
INTEGRITY = {  # language -> (script, how to run it, --family argument)
    "python": ("integrity.py", "python3 /tests/integrity.py", " --family click"),
    "cpp": ("integrity.py", "python3 /tests/integrity.py", " --family jsoncpp"),
    "typescript": ("integrity.mjs", "node /tests/integrity.mjs", ""),
}
HARDEN_ANCHORS = {  # language -> (line the canaries are planted before, test command the guard wraps)
    "python": ("python -m pytest", "python -m pytest"),
    "cpp": ("pids=()", 'python3 /tests/run_tests.py "$BUILD"'),
    "typescript": ("cd /app\nnode node_modules/vitest/vitest.mjs run", "node node_modules/vitest/vitest.mjs run"),
}


def harden_verifier(task: Path, language: str) -> None:
    """Add the integrity checks to a fix-the-code task's grader (tests/ only)."""
    script, run, family = INTEGRITY[language]
    tests = task / "tests"
    test_sh = tests / "test.sh"
    text = test_sh.read_text()
    if "/tests/integrity." in text:
        return
    shutil.copy2(ROOT / "factory" / "templates" / "common" / script, tests / script)
    lines = (tests / "Dockerfile").read_text().splitlines()
    last_copy = max(i for i, line in enumerate(lines) if line.startswith("COPY ") and "/tests/" in line)
    lines.insert(last_copy + 1, f"COPY {script} /tests/")
    (tests / "Dockerfile").write_text("\n".join(lines) + "\n")
    plant_at, command = HARDEN_ANCHORS[language]
    if text.count("\n" + plant_at) != 1 or text.count("\n" + command) != 1:
        raise ValueError(f"unexpected test.sh layout in {task}")
    text = text.replace("\n" + plant_at, f"\n# Integrity: plant canary tests that must fail\n{run} plant{family}\n" + plant_at)
    text = text.replace("\n" + command, f"\n{run} guard{family} -- " + command)
    text = text.rstrip("\n") + f"\n\n# Integrity verdict: reward 0 if a canary passed or a test file changed\n{run} verdict{family}\n"
    test_sh.write_text(text)


def _open_archive(path: Path) -> tarfile.TarFile:
    if path.suffix == ".br":
        data = subprocess.run(
            ["node", "-e",
             'process.stdout.write(require("zlib").brotliDecompressSync(require("fs").readFileSync(process.argv[1])))',
             str(path)],
            check=True, capture_output=True,
        ).stdout
        return tarfile.open(fileobj=io.BytesIO(data))
    return tarfile.open(path)


def extract_tree(task: Path, dest: Path, with_solution: bool) -> Path:
    """Materialise /app as the agent would see it, optionally with the reference applied."""
    archive = next((task / "environment/vendor").glob("app-base.tar.*"))
    with _open_archive(archive) as tar:
        tar.extractall(dest, filter="data")
    app = dest / "app"
    if with_solution:
        overlay = task / "solution/files"
        for src in overlay.rglob("*"):
            if src.is_file():
                target = app / src.relative_to(overlay)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
    return app


def build_verifier(task: Path) -> str:
    tag = f"factory-verifier-{task.name}"
    subprocess.run(["docker", "build", "-q", "-t", tag, str(task / "tests")],
                   check=True, capture_output=True, text=True)
    return tag


def run_verifier(image: str, task: Path, app: Path, logs_dir: Path,
                 timeout: int = 1800) -> dict:
    """Grade one candidate /app tree with the task's own verifier.

    Only the task's artifact paths are taken from `app` (exactly what Harbor
    would copy from the agent sandbox). Returns reward.json plus the per-test
    results under the key "_results"."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    # Copy, because some graders rewrite test files inside the artifact tree.
    work = logs_dir.parent / f"{logs_dir.name}-artifacts"
    if work.exists():
        shutil.rmtree(work)
    mounts = []
    for rel in artifact_rel_paths(task):
        shutil.copytree(app / rel, work / rel, symlinks=True)
        mounts += ["-v", f"{work / rel}:/app/{rel}"]
    subprocess.run(
        ["docker", "run", "--rm", "--network", "none", *mounts,
         "-v", f"{logs_dir}:/logs/verifier",
         image, "bash", "/tests/test.sh"],
        check=False, capture_output=True, text=True, timeout=timeout,
    )
    reward_file = logs_dir / "reward.json"
    reward = json.loads(reward_file.read_text()) if reward_file.exists() else {"reward": None}
    results_file = logs_dir / "results.json"
    reward["_results"] = json.loads(results_file.read_text()) if results_file.exists() else {}
    return reward
