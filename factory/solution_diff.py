"""Reference solutions as patches: write and verify solution/solution.diff.

Every task ships its reference solution twice: as files (solution/files/,
copied into /app by solve.sh) and as one patch (solution/solution.diff). The
generator writes the patch for generated tasks; this script writes it for the
hand-made tasks and then verifies it for every task:

  1. the patch is exactly the diff from the code the agent receives
     (environment/vendor/app-base.tar.*) to the reference files, and
  2. `git apply` succeeds on that code, and the result is byte-identical to
     solution/files/.

Results go to validation/solution-diffs.json (used by factory/certify.py).

Usage: python factory/solution_diff.py [--write-handmade]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import SOLUTION_DIFF_HEADER, _open_archive, file_diff  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def all_tasks() -> list[Path]:
    hand = [p for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists()]
    gen = [p for p in (ROOT / "tasks" / "generated").glob("*/*") if (p / "task.toml").exists()]
    return sorted(hand) + sorted(gen)


def reference_files(task: Path) -> dict[str, bytes]:
    root = task / "solution" / "files"
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def starting_files(task: Path, rels: list[str]) -> dict[str, bytes | None]:
    """The given files as the agent receives them (None if absent)."""
    archive = next((task / "environment" / "vendor").glob("app-base.tar.*"))
    out: dict[str, bytes | None] = {rel: None for rel in rels}
    with _open_archive(archive) as tar:
        for rel in rels:
            try:
                member = tar.getmember(f"app/{rel}")
            except KeyError:
                continue
            out[rel] = tar.extractfile(member).read()
    return out


def expected_diff(task: Path) -> str:
    after = reference_files(task)
    before = starting_files(task, list(after))
    return SOLUTION_DIFF_HEADER + "".join(
        file_diff(None if before[rel] is None else before[rel].decode(), after[rel].decode(), rel)
        for rel in sorted(after))


def verify(task: Path) -> dict:
    diff_file = task / "solution" / "solution.diff"
    if not diff_file.exists():
        return {"present": False, "matches_expected": False, "applies": False, "result_matches": False}
    after = reference_files(task)
    before = starting_files(task, list(after))
    text = diff_file.read_text()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for rel, data in before.items():
            if data is not None:
                (work / rel).parent.mkdir(parents=True, exist_ok=True)
                (work / rel).write_bytes(data)
        proc = subprocess.run(["git", "apply", "--whitespace=nowarn", str(diff_file.resolve())],
                              cwd=work, capture_output=True, text=True)
        applies = proc.returncode == 0
        result_matches = applies and all((work / rel).exists() and (work / rel).read_bytes() == data
                                         for rel, data in after.items())
    added = sum(1 for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in text.splitlines() if line.startswith("-") and not line.startswith("---"))
    return {"present": True, "matches_expected": text == expected_diff(task), "applies": applies,
            "result_matches": result_matches, "files": len(after), "lines_added": added,
            "lines_removed": removed, **({} if applies else {"error": proc.stderr.strip()[:300]})}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-handmade", action="store_true",
                    help="(re)write solution.diff for hand-made tasks (generated tasks get it from generate.py)")
    args = ap.parse_args()
    if args.write_handmade:
        for task in all_tasks():
            if task.parent == ROOT / "tasks":
                (task / "solution" / "solution.diff").write_text(expected_diff(task))
                print("[..] wrote", (task / "solution" / "solution.diff").relative_to(ROOT))
    results = {}
    for task in all_tasks():
        r = verify(task)
        results[task.name] = r
        ok = all(r[k] for k in ("present", "matches_expected", "applies", "result_matches"))
        print(f"[{'OK' if ok else 'FAIL'}] {task.name}: "
              + (f"{r['files']} file(s), +{r['lines_added']}/-{r['lines_removed']}" if r["present"] else "missing")
              + ("" if ok else f"  {r}"))
    (ROOT / "validation" / "solution-diffs.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
    good = sum(all(r[k] for k in ("present", "matches_expected", "applies", "result_matches")) for r in results.values())
    print(f"-> {good}/{len(results)} reference patches apply cleanly and reproduce the reference files")
    return 0 if good == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
