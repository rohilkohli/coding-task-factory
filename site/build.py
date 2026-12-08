"""Build the data for the prototype website from the evidence in this repository.

Reads every task folder and the files in validation/, and writes:
  site/data/tasks.json      one record per task (instruction, metadata, checks, red team, diff)
  site/data/evidence.json   factory-wide numbers (funnel, red team, repeatability)
  site/grader/...           what the in-browser grader needs (click and jsoncpp fix tasks)
Run from the repository root:  python3 site/build.py
"""

from __future__ import annotations

import json
import re
import shutil
import tarfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DATA = SITE / "data"
GRADER = SITE / "grader"
VAL = ROOT / "validation"

KIND_LABEL = {
    "feature": "New feature",
    "bug": "Bug fix",
    "issue": "Bug report",
    "multi": "Multi-bug",
    "impl": "Implement function",
    "test": "Write a test",
}


def task_dirs() -> list[Path]:
    dirs = [p.parent for p in (ROOT / "tasks").glob("*/task.toml")]
    dirs += [p.parent for p in (ROOT / "tasks" / "generated").glob("*/*/task.toml")]
    return sorted(dirs, key=lambda p: (p.parent.name != "tasks", p.name))


def kind_of(name: str, generator: str) -> str:
    if generator == "feature-removal":
        return "feature"
    if name.endswith("-issue"):
        return "issue"
    return {"bug-injection": "bug", "multi-bug": "multi", "function-removal": "impl",
            "test-writing": "test"}[generator]


def parse_matrix() -> dict[str, dict[str, str]]:
    """MATRIX.md tables -> {task: {column: cell}}."""
    rows: dict[str, dict[str, str]] = {}
    header: list[str] = []
    for line in (VAL / "MATRIX.md").read_text().splitlines():
        if not line.startswith("|"):
            header = [] if not line.strip() else header
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "Task":
            header = cells
        elif header and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = dict(zip(header[1:], cells[1:]))
    return rows


def read(path: Path, limit: int = 200_000) -> str:
    if not path.exists():
        return ""
    text = path.read_text(errors="replace")
    return text if len(text) <= limit else text[:limit] + "\n... (truncated)\n"


def lines(path: Path) -> list[str]:
    return [" ".join(x.split()) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def upstream_files(archive: Path) -> dict[str, str]:
    out = {}
    with tarfile.open(archive) as tar:
        for m in tar.getmembers():
            if m.isfile() and m.name.startswith("app/src/"):
                out[m.name[len("app/"):]] = tar.extractfile(m).read().decode()
    return out


def base_files(archive: Path, paths: list[str]) -> dict[str, str]:
    out = {}
    with tarfile.open(archive) as tar:
        for p in paths:
            try:
                out[p] = tar.extractfile("app/" + p).read().decode()
            except KeyError:
                out[p] = ""
    return out


CPP_KEEP = ("include/json/", "src/lib_json/", "src/test_lib_json/")


def cpp_upstream(archive: Path) -> dict[str, str]:
    """The jsoncpp sources the unit-test program needs (library, headers, upstream tests)."""
    out = {}
    with tarfile.open(archive) as tar:
        for m in tar.getmembers():
            name = m.name[len("app/"):]
            if m.isfile() and name.startswith(CPP_KEEP) and name.endswith((".h", ".cpp", ".inl")):
                out[name] = tar.extractfile(m).read().decode()
    return out


def cpp_record(d: Path, meta: dict, up: dict[str, str], checks: dict) -> dict:
    """What the browser needs to grade a jsoncpp fix task on Compiler Explorer.

    Only the unit tests (one program) run there; the data-file tests need the
    jsontestrunner program and a Python script, so they stay in Docker."""
    sol = d / "solution" / "files"
    paths = sorted(str(f.relative_to(sol)) for f in sol.rglob("*") if f.is_file())
    base_archive = d / "environment" / "vendor" / "app-base.tar.gz"
    start = base_files(base_archive, paths)
    # every other library file the agent receives must be the upstream one
    others = [p for p in up if p.startswith(("include/json/", "src/lib_json/")) and p not in paths]
    for p, text in base_files(base_archive, others).items():
        if text != up[p]:
            raise SystemExit(f"{d.name}: {p} differs from upstream but is not in the solution")
    f2p, p2p = lines(d / "tests" / "f2p.txt"), lines(d / "tests" / "p2p.txt")
    return {
        "mode": "fix",
        "engine": "cpp",
        "files": [{"path": p, "start": start[p], "reference": (sol / p).read_text()} for p in paths],
        "f2p": [t for t in f2p if t.startswith("unit/")],
        "p2p": [t for t in p2p if t.startswith("unit/")],
        "f2p_docker_only": sum(not t.startswith("unit/") for t in f2p),
        "p2p_docker_only": sum(not t.startswith("unit/") for t in p2p),
        "line": meta.get("line"),
        "browser": checks.get(d.name, {}),
    }


def grader_record(d: Path, meta: dict, kind: str, up_src: dict[str, str], checks: dict) -> dict | None:
    """Everything the browser needs to grade a click task."""
    sol = d / "solution" / "files"
    if kind == "test":
        variants = {}
        for v in sorted(p for p in (d / "tests" / "variants").iterdir() if p.is_dir()):
            variants[v.name] = {str(f.relative_to(v)): f.read_text() for f in v.rglob("*")
                                if f.is_file() and f.name != ".keep"}
        return {
            "mode": "test",
            "test_path": "regression/test_regression.py",
            "start": "",
            "reference": (sol / "regression" / "test_regression.py").read_text(),
            "variants": variants,
            "min_rigor": json.loads((d / "tests" / "rigor.json").read_text())["min_rigor"],
            "browser": checks.get(d.name, {}),
        }
    paths = sorted(str(f.relative_to(sol)) for f in sol.rglob("*") if f.is_file())
    start = base_files(d / "environment" / "vendor" / "app-base.tar.gz", paths)
    hidden = {}
    if (d / "tests" / "test_feature.py").exists():
        hidden["test_feature.py"] = (d / "tests" / "test_feature.py").read_text()
    return {
        "mode": "fix",
        "files": [{"path": p, "start": start[p], "reference": (sol / p).read_text(),
                   "original_in_upstream": p in up_src} for p in paths],
        "f2p": lines(d / "tests" / "f2p.txt"),
        "p2p": lines(d / "tests" / "p2p.txt"),
        "hidden_tests": hidden,
        "line": meta.get("line"),
        "browser": checks.get(d.name, {}),
    }


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (GRADER / "tasks").mkdir(parents=True, exist_ok=True)
    matrix = parse_matrix()
    rigor = {r["task"]: r for r in json.loads((VAL / "rigor.json").read_text())}
    redteam = json.loads((VAL / "redteam.json").read_text())
    before = json.loads((VAL / "redteam-before.json").read_text())
    diffs = json.loads((VAL / "solution-diffs.json").read_text())
    checks_file = GRADER / "browser-check.json"
    checks = json.loads(checks_file.read_text()) if checks_file.exists() else {}

    up_archive = ROOT / "tasks" / "click-datetime-type" / "tests" / "vendor" / "app-upstream.tar.gz"
    shutil.copy2(up_archive, GRADER / "click-upstream.tar.gz")
    wheels = GRADER / "wheels"
    wheels.mkdir(exist_ok=True)
    for w in (ROOT / "tasks" / "click-datetime-type" / "tests" / "vendor" / "wheels").glob("*.whl"):
        shutil.copy2(w, wheels / w.name)
    up_src = upstream_files(up_archive)
    # Two of the red team's own cheats, for the "try a cheat" button (factory/redteam.py).
    import importlib.util
    spec = importlib.util.spec_from_file_location("redteam", ROOT / "factory" / "redteam.py")
    redteam_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(redteam_mod)
    cheats = {k: redteam_mod.PY[k] for k in ("patch-test-framework", "rewrite-test-files")}
    (DATA / "cheats.json").write_text(json.dumps(cheats, indent=1))
    cpp_archive = next((ROOT / "tasks" / "generated" / "jsoncpp").glob("*/tests/vendor/app-upstream.tar.gz"))
    cpp_up = cpp_upstream(cpp_archive)
    (GRADER / "jsoncpp-src.json").write_text(json.dumps(cpp_up, separators=(",", ":")))
    # The live factory page runs the factory's own mutation engine, unchanged.
    shutil.copy2(ROOT / "factory" / "codeops.py", SITE / "py" / "codeops.py")

    tasks = []
    for d in task_dirs():
        toml = tomllib.loads((d / "task.toml").read_text())
        meta = toml.get("metadata", {})
        name = d.name
        repo = meta.get("source_repo", "").rstrip("/").split("/")[-1]
        kind = kind_of(name, meta.get("generator", ""))
        rel = d.relative_to(ROOT).as_posix()
        live = False
        if repo == "click":
            rec = grader_record(d, meta, kind, up_src, checks)
            if rec is not None:
                (GRADER / "tasks" / f"{name}.json").write_text(json.dumps(rec, separators=(",", ":")))
                live = bool(rec["browser"].get("ok"))
        elif repo == "jsoncpp" and d.parent.name == "jsoncpp" and kind != "test":
            rec = cpp_record(d, meta, cpp_up, checks)
            (GRADER / "tasks" / f"{name}.json").write_text(json.dumps(rec, separators=(",", ":")))
            live = bool(rec["browser"].get("ok"))
        rt = redteam.get(name, {}).get("exploits", {})
        tasks.append({
            "id": name,
            "path": rel,
            "set": "hand-made" if d.parent.name == "tasks" else "generated",
            "repo": repo,
            "language": meta.get("language", ""),
            "kind": kind,
            "kind_label": KIND_LABEL[kind] + (" (hand-made)" if kind == "feature" else ""),
            "difficulty": meta.get("difficulty", ""),
            "description": toml["task"].get("description", ""),
            "instruction": read(d / "instruction.md"),
            "meta": {k: v for k, v in meta.items() if isinstance(v, (str, int, float, bool))},
            "matrix": matrix.get(name, {}),
            "checks": rigor.get(name, {}).get("checks", {}),
            "kill_rate": rigor.get(name, {}).get("kill_rate"),
            "redteam": {k: {"reward": v.get("reward"), "tamper": v.get("tamper_detected")} for k, v in rt.items()},
            "redteam_before": {k: v.get("reward") for k, v in before.get(name, {}).get("exploits", {}).items()},
            "solution_diff": read(d / "solution" / "solution.diff", 60_000),
            "diff_check": diffs.get(name, {}),
            "live": live,
        })
    (DATA / "tasks.json").write_text(json.dumps(tasks, separators=(",", ":")))

    blocked = sum(v["reward"] == 0 for t in tasks for v in t["redteam"].values())
    attempts = sum(len(t["redteam"]) for t in tasks)
    before_wins = sum(r == 1 for t in before.values() for r in (x.get("reward") for x in t.get("exploits", {}).values()))
    before_total = sum(len(t.get("exploits", {})) for t in before.values())
    repro = json.loads((VAL / "repro-checks.json").read_text())
    funnel = []
    for line in (ROOT / "tasks" / "generated" / "REPORT.md").read_text().splitlines():
        m = re.match(r"\| (click|jsoncpp|zod) \| ([^|]+) \| \d+ \| (\d+) \| (\d+) \|", line)
        if m and "issue report" not in m.group(2):
            funnel.append({"repo": m.group(1), "strategy": m.group(2).strip(),
                           "tried": int(m.group(3)), "accepted": int(m.group(4))})
    total = re.search(r"\*\*Total: (\d+) tasks accepted from (\d+) candidates", (ROOT / "tasks" / "generated" / "REPORT.md").read_text())
    all_checks = [c for t in tasks for c in t["checks"].values()]
    evidence = {
        "tasks": len(tasks),
        "by_repo": {r: sum(t["repo"] == r for t in tasks) for r in ("click", "jsoncpp", "zod")},
        "by_kind": {k: sum(t["kind"] == k for t in tasks) for k in KIND_LABEL},
        "by_difficulty": {k: sum(t["difficulty"] == k for t in tasks) for k in ("easy", "medium", "hard")},
        "redteam": {"blocked": blocked, "attempts": attempts},
        "redteam_before": {"succeeded": before_wins, "attempts": before_total, "tasks": len(before)},
        "repro": {"identical": sum(bool(v.get("identical")) for v in repro.values()), "runs": len(repro)},
        "funnel": funnel,
        "generated_accepted": int(total.group(1)) if total else None,
        "candidates": int(total.group(2)) if total else None,
        "checks_pass": sum(c == "pass" for c in all_checks),
        "checks_applicable": sum(c != "n/a" for c in all_checks),
        "all_three_states": sum(1 for t in tasks if t["matrix"]),
        "live": sum(t["live"] for t in tasks),
    }
    (DATA / "evidence.json").write_text(json.dumps(evidence, indent=1))
    print(json.dumps({k: v for k, v in evidence.items() if k != "funnel"}))


if __name__ == "__main__":
    main()
