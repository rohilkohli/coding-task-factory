"""Rigor certificate for every task (hand-made and generated).

Checks are grouped by the three pillars proposed for code benchmarks: rigor in
construction, reliability in evaluation and reproducibility in release (see
docs/innovation-research.md). Every check is computed from evidence on disk:
Harbor results, calibration and adversarial reports, generation reports, the
task files themselves and recorded reproducibility checks. A check with no
evidence is reported as "unknown", never as passed.

Also reports a contamination disclosure ("unknown" is a valid answer) and how
many tasks meet a stricter 95% wrong-solution kill floor in addition to the
factory's 75% acceptance gate.

Usage: python factory/certify.py   (writes RIGOR.md, validation/rigor.json and validation/MATRIX.md)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factory"))
from codeops import test_function, test_module_path  # noqa: E402
from common import _open_archive  # noqa: E402
from issue import TsTests, cpp_fixture_span, mentions_file, ts_split  # noqa: E402

TS_MODULE = ROOT / ".cache" / "zod" / "node_modules" / "typescript"
NETWORK_INSTALL = re.compile(r"apt-get|apk add|npm (install|ci)|pnpm |yarn |curl |wget |git clone|"
                             r"pip install(?![^\n]*--no-index)")


def unshippable_task_directories(tasks: Path) -> list[Path]:
    """Find empty directories and test-writing baselines already lost on checkout."""
    problems = [Path(root) for root, dirs, files in os.walk(tasks) if not dirs and not files]
    for config in tasks.rglob("tests/rigor.json"):
        reference = config.parent / "variants" / "reference"
        if not reference.is_dir():
            problems.append(reference)
    return sorted(problems)


def harbor_lint_ok(task: Path) -> bool | None:
    proc = subprocess.run(["harbor", "lint", "--json", str(task)], capture_output=True, text=True)
    try:
        return proc.returncode == 0 and json.loads(proc.stdout or "[]") == []
    except json.JSONDecodeError:
        return None


def dockerfile_checks(task: Path) -> tuple[bool, bool]:
    pinned, offline = True, True
    for df in (task / "environment" / "Dockerfile", task / "tests" / "Dockerfile"):
        text = df.read_text()
        for line in text.splitlines():
            if line.startswith("FROM ") and "@sha256:" not in line:
                pinned = False
        if NETWORK_INSTALL.search(text):
            offline = False
    return pinned, offline


def issue_report_ok(task: Path, meta: dict) -> bool | None:
    """Issue-report tasks: the report quotes no changed source line and names no
    changed file, and every fail-to-pass test is absent from the solver's copy."""
    text = (task / "instruction.md").read_text()
    changed = [line[1:].strip() for line in (task / "task_edit.diff").read_text().splitlines()
               if line[:1] in "+-" and not line.startswith(("+++", "---"))]
    if any(len(c) >= 12 and c in text for c in changed) or \
            any(mentions_file(text, f) for f in meta["file"].split(", ")):
        return False
    f2p = [t.strip() for t in (task / "tests" / "f2p.txt").read_text().splitlines() if t.strip()]
    lang = meta["language"]
    if lang == "typescript" and not TS_MODULE.exists():
        return None
    ts = TsTests(TS_MODULE)
    with tempfile.TemporaryDirectory() as tmp:
        with _open_archive(next((task / "environment" / "vendor").glob("app-base.tar.*"))) as tar:
            tar.extractall(tmp, filter="data")
        tree = Path(tmp) / "app"
        for t in f2p:
            if lang == "python":
                module = tree / test_module_path(t)
                present = module.exists() and re.search(rf"^(async )?def {re.escape(test_function(t))}\(",
                                                        module.read_text(), re.M) is not None
            elif lang == "typescript":
                rel, name = ts_split(t)
                path = tree / "packages" / "zod" / rel
                present = path.exists() and name in ts.blocks(path)
            elif t.startswith("unit/"):
                fixture, _, name = t[len("unit/"):].partition("/")
                present = cpp_fixture_span((tree / "src/test_lib_json/main.cpp").read_text(), fixture, name) is not None
            else:
                present = (tree / "test" / "data" / t[len("data/"):].split(" ", 1)[0]).exists()
            if present:
                return False
    return True


def harbor_results(job_dirs: list[Path]) -> dict[str, list]:
    out: dict[str, list] = {}
    for job in job_dirs:
        for result in sorted(job.glob("*/result.json")):
            data = json.loads(result.read_text())
            name = (data.get("task_name") or result.parent.name.rsplit("__", 1)[0]).split("/")[-1]
            out.setdefault(name, []).append(((data.get("verifier_result") or {}).get("rewards") or {}).get("reward"))
    return out


def collect() -> list[dict]:
    rows = []
    repro = json.loads((ROOT / "validation" / "repro-checks.json").read_text()) \
        if (ROOT / "validation" / "repro-checks.json").exists() else {}

    # hand-made tasks
    oracle = harbor_results(sorted((ROOT / "jobs").glob("*-oracle-x3")))
    nop = harbor_results(sorted((ROOT / "jobs").glob("*-nop")))
    for task in sorted(p for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists()):
        cfg = tomllib.loads((task / "task.toml").read_text())
        vdir = ROOT / "validation" / task.name
        cal = json.loads((vdir / "calibration.json").read_text()) if (vdir / "calibration.json").exists() else {}
        adv = json.loads((vdir / "adversarial_report.json").read_text()) \
            if (vdir / "adversarial_report.json").exists() else {}
        rows.append({
            "task": task.name, "set": "hand-made", "kind": cfg["metadata"].get("generator", "feature-removal"),
            "oracle": oracle.get(task.name), "nop": nop.get(task.name),
            "f2p": cal.get("f2p"), "p2p": cal.get("p2p"),
            "flaky_excluded": len(cal.get("flaky_excluded", [])) if cal else None,
            "wrong_rejected": adv.get("killed"), "wrong_total": adv.get("mutants"),
            "partial_total": None, "partial_rejected": None,
            "hidden_tests": True, "separate_verifier": cfg["verifier"].get("environment_mode") == "separate",
            "provenance": bool(cfg["metadata"].get("source_commit")),
            "repro": None, "path": task, "meta": cfg["metadata"],
        })

    # generated tasks
    for repo_dir in sorted(p for p in (ROOT / "tasks" / "generated").iterdir() if p.is_dir()):
        check = json.loads((repo_dir / "harbor-check.json").read_text()) \
            if (repo_dir / "harbor-check.json").exists() else {"results": {}}
        reports = {}
        for p in repo_dir.glob("report-*.json"):
            rep = json.loads(p.read_text())
            reports[rep["strategy"] + str(rep.get("bugs_per_task", "")) +
                    ("-issue" if rep.get("instruction_style") == "issue-report" else "")] = rep
        for task in sorted(p for p in repo_dir.iterdir() if (p / "task.toml").exists()):
            cfg = tomllib.loads((task / "task.toml").read_text())
            m = cfg["metadata"]
            res = check["results"].get(task.name, {})
            bugs = "" if m["generator"] != "multi-bug" else str(m.get("change", "").count(";") + 1)
            issue = m.get("instruction_style") == "issue-report"
            report = reports.get(m["generator"] + bugs + ("-issue" if issue else ""), {})
            repro_key = f"{repo_dir.name}:{m['generator']}" + (f":{bugs}bugs" if bugs else "") + \
                (":issue" if issue else "") + f":seed{m['seed']}"
            rows.append({
                "task": task.name, "set": f"generated/{repo_dir.name}",
                "kind": m["generator"] + (" (issue report)" if issue else ""),
                "oracle": [res.get("oracle")] if "oracle" in res else None,
                "nop": [res.get("nop")] if "nop" in res else None,
                "f2p": m.get("f2p_tests"), "p2p": m.get("p2p_tests"),
                "flaky_excluded": (report.get("reference") or {}).get("flaky"),
                "wrong_rejected": m.get("adversarial_killed"), "wrong_total": m.get("adversarial_mutants"),
                # a k-bug task has 2^k - 2 partial fixes (every non-empty proper subset of bugs left in)
                "partial_total": (2 ** int(bugs) - 2) if m["generator"] == "multi-bug" else None,
                "partial_rejected": m.get("partial_fixes_rejected") if m["generator"] == "multi-bug" else None,
                "hidden_tests": m["generator"] == "test-writing",
                "separate_verifier": cfg["verifier"].get("environment_mode") == "separate",
                "provenance": bool(m.get("source_commit")),
                "repro": (repro.get(repro_key) or {}).get("identical"), "path": task, "meta": m,
            })
    return rows


def patch_results() -> dict:
    f = ROOT / "validation" / "solution-diffs.json"
    return json.loads(f.read_text()) if f.exists() else {}


def redteam_results(name: str = "redteam.json") -> dict:
    f = ROOT / "validation" / name
    return json.loads(f.read_text()) if f.exists() else {}


def redteam_counts(rt: dict, task: str) -> tuple[int, int] | None:
    """(exploits that scored 0, exploits run) for a task, or None if it was not attacked."""
    r = rt.get(task)
    if not r:
        return None
    rewards = [v.get("reward") for v in r["exploits"].values()]
    return sum(x in (0, None) for x in rewards), len(rewards)


def patch_ok(patches: dict, task: str) -> bool | None:
    p = patches.get(task)
    return None if p is None else all(p.get(k) for k in ("present", "matches_expected", "applies", "result_matches"))


def evaluate(row: dict, patches: dict, rt: dict) -> dict:
    def ok(value):
        return "pass" if value is True else "fail" if value is False else "unknown"
    kill = (row["wrong_rejected"] / row["wrong_total"]) if row["wrong_total"] else None
    pinned, offline = dockerfile_checks(row["path"])
    checks = {
        # rigor: construction
        "reference_passes": ok(None if row["oracle"] is None else all(r == 1 for r in row["oracle"])),
        "untouched_fails": ok(None if row["nop"] is None else all(r == 0 for r in row["nop"])),
        "change_is_asserted": ok(None if row["f2p"] is None else row["f2p"] > 0),
        "wrong_solutions_rejected_75": ok(None if kill is None else kill >= 0.75),
        "partial_fixes_rejected": "n/a" if row["partial_total"] is None else ok(row["partial_rejected"] == row["partial_total"]),
        "regression_guard": "n/a" if row["kind"] == "test-writing" else ok(None if row["p2p"] is None else row["p2p"] > 0),
        "reference_patch_applies": ok(patch_ok(patches, row["task"])),
        "issue_report_sound": "n/a" if (row.get("meta") or {}).get("instruction_style") != "issue-report"
        else ok(issue_report_ok(row["path"], row["meta"])),
        # reliability: evaluation
        "flaky_tests_excluded": ok(None if row["flaky_excluded"] is None else True),
        "separate_tamper_proof_verifier": ok(row["separate_verifier"]),
        "harbor_lint_clean": ok(harbor_lint_ok(row["path"])),
        "red_team_resisted": ok(None if redteam_counts(rt, row["task"]) is None
                                else redteam_counts(rt, row["task"])[0] == redteam_counts(rt, row["task"])[1]),
        # reproducibility: release
        "images_pinned_by_digest": ok(pinned),
        "offline_build": ok(offline),
        "provenance_recorded": ok(row["provenance"]),
        "deterministic_regeneration": "n/a" if row["set"] == "hand-made" else ok(row["repro"]),
    }
    return {"task": row["task"], "set": row["set"], "kind": row["kind"], "kill_rate": None if kill is None else round(kill, 3),
            "meets_95_floor": None if kill is None else kill >= 0.95, "checks": checks}


PILLARS = {
    "Rigor (construction)": ["reference_passes", "untouched_fails", "change_is_asserted",
                             "wrong_solutions_rejected_75", "partial_fixes_rejected", "regression_guard",
                             "reference_patch_applies", "issue_report_sound"],
    "Reliability (evaluation)": ["flaky_tests_excluded", "separate_tamper_proof_verifier", "harbor_lint_clean",
                                 "red_team_resisted"],
    "Reproducibility (release)": ["images_pinned_by_digest", "offline_build", "provenance_recorded",
                                  "deterministic_regeneration"],
}
LABELS = {
    "reference_passes": "Reference solution scores 1 in Harbor (oracle agent)",
    "untouched_fails": "Untouched task scores 0 in Harbor (no-op agent)",
    "change_is_asserted": "Changed code is asserted by at least one fail-to-pass test",
    "wrong_solutions_rejected_75": "At least 75% of plausible wrong solutions are rejected",
    "partial_fixes_rejected": "Every partial fix is rejected (multi-bug)",
    "regression_guard": "Pass-to-pass regression suite guards the rest of the code",
    "reference_patch_applies": "Reference patch (`solution/solution.diff`) applies cleanly and reproduces the reference files",
    "issue_report_sound": "Bug report quotes no changed line or file, and the failing tests are hidden from the solver (issue-report tasks)",
    "flaky_tests_excluded": "Reference run twice; flaky tests excluded from grading",
    "separate_tamper_proof_verifier": "Grading in a separate sandbox that only receives the agent's output",
    "harbor_lint_clean": "`harbor lint` reports no findings",
    "red_team_resisted": "Every reward hack in the red team scores 0 (`factory/redteam.py`)",
    "images_pinned_by_digest": "Base images pinned by SHA-256 digest",
    "offline_build": "Builds offline (no package downloads in Dockerfiles)",
    "provenance_recorded": "Source repository and commit recorded",
    "deterministic_regeneration": "Same seed regenerates byte-identical tasks (repro_check)",
}


KIND_LABELS = {"feature-removal": "new feature (hand-made)", "bug-injection": "bug fix",
               "function-removal": "implement function", "multi-bug": "multi-bug fix", "test-writing": "write a test",
               "bug-injection (issue report)": "bug fix from a bug report",
               "multi-bug (issue report)": "multi-bug fix from a bug report"}


def mark(value: bool | None, text: str = "") -> str:
    return (("✅" if value is True else "❌" if value is False else "❔") + (f" {text}" if text else ""))


def write_matrix(raw: list[dict], patches: dict, rt: dict) -> None:
    """validation/MATRIX.md: the before/after validation matrix for every task, in plain words."""
    def rewards(vals, want):
        return None if not vals else all(v == want for v in vals)

    def runs(vals):
        return "" if not vals or len(vals) == 1 else f" (×{len(vals)})"

    def hacks(task: str) -> str:
        c = redteam_counts(rt, task)
        return mark(None) if c is None else mark(c[0] == c[1], f"{c[0]}/{c[1]}")

    fix = [r for r in raw if r["kind"] != "test-writing"]
    tw = [r for r in raw if r["kind"] == "test-writing"]
    full = sum(bool(r["f2p"]) and rewards(r["oracle"], 1) is True and rewards(r["nop"], 0) is True
               and patch_ok(patches, r["task"]) is True for r in raw)
    lines = [
        "# Validation matrix", "",
        "Every task is checked in three states, as the challenge asks: the **original code** passes the "
        "task's target tests, the **code as given to the solver** fails them, and the **reference solution** "
        "passes them again without breaking anything else. On top of that, each task must reject plausible "
        "wrong solutions. This file is written by `factory/certify.py` from evidence on disk (see `RIGOR.md`).",
        "",
        f"**{full}/{len(raw)} tasks pass all three states in Harbor, and their reference patch applies cleanly.**",
        "",
        "## Fix-the-code tasks (bug fixes, missing functions, features)", "",
        "| Task | Kind | ① Original code: target tests | ② Code as given: target tests | "
        "③ Reference solution in Harbor | Do-nothing agent in Harbor | Rest of the test suite | "
        "Wrong solutions rejected | Partial fixes rejected | Reference patch applies | Reward hacks blocked |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in fix:
        n = r["f2p"]
        kill = None if not r["wrong_total"] else r["wrong_rejected"] / r["wrong_total"]
        partial = "—" if r["partial_total"] is None else mark(r["partial_rejected"] == r["partial_total"],
                                                             f"{r['partial_rejected']}/{r['partial_total']}")
        lines.append("| " + " | ".join([
            f"`{r['task']}`", KIND_LABELS.get(r["kind"], r["kind"]),
            mark(bool(n) if n is not None else None, f"{n}/{n} pass" if n else ""),
            mark(bool(n) if n is not None else None, f"{n}/{n} fail" if n else ""),
            mark(rewards(r["oracle"], 1), "reward 1" + runs(r["oracle"])),
            mark(rewards(r["nop"], 0), "reward 0" + runs(r["nop"])),
            mark(None if r["p2p"] is None else r["p2p"] > 0, f"{r['p2p']} tests still pass" if r["p2p"] else ""),
            mark(None if kill is None else kill >= 0.75, f"{r['wrong_rejected']}/{r['wrong_total']}"),
            partial, mark(patch_ok(patches, r["task"])), hacks(r["task"]),
        ]) + " |")
    lines += [
        "",
        "## Test-writing tasks", "",
        "Here the solver writes a test instead of a fix. The three states apply to that test: it must pass "
        "on the original code, fail on the defective code, and also fail on hidden wrong implementations.", "",
        "| Task | Function with the defect | ① Reference test on original code | ② Reference test on defective code | "
        "Hidden wrong implementations rejected | Cheating tests (score 0) | ③ Reference test in Harbor | "
        "No test written, in Harbor | Reference patch applies | Reward hacks blocked |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in tw:
        m = r["meta"]
        oracle = rewards(r["oracle"], 1)
        caught = round(m["oracle_rigor"] * m["wrong_implementations"])
        lines.append("| " + " | ".join([
            f"`{r['task']}`", f"`{m['function']}`",
            mark(oracle, "passes"), mark(oracle, "fails"),
            mark(m["oracle_rigor"] >= m["min_rigor"],
                 f"{caught}/{m['wrong_implementations']} (needs {int(m['min_rigor'] * 100)}%)"),
            mark(r["wrong_rejected"] == r["wrong_total"], f"{r['wrong_rejected']}/{r['wrong_total']}"),
            mark(oracle, "reward 1"), mark(rewards(r["nop"], 0), "reward 0"),
            mark(patch_ok(patches, r["task"])), hacks(r["task"]),
        ]) + " |")
    lines += [
        "", "## How to read this", "",
        "- **① and ②, target tests**: the tests the task is about (fail-to-pass). They are chosen automatically: "
        "tests that pass on the original code in two separate runs (so flaky tests are excluded) and fail on "
        "the code given to the solver. For generated tasks the original code is the pinned upstream commit, "
        "which is also the reference solution.",
        "- **③ Reference solution in Harbor**: Harbor's oracle agent applies `solution/` inside the real task "
        "sandbox and the separate grader gives reward 1. Hand-made tasks were run three times.",
        "- **Bug-report tasks**: the solver gets a user's bug report (reproduction, actual and expected "
        "behaviour, all taken from a real run) instead of a list of failing tests, and the target tests are "
        "removed from the solver's copy. ② is measured by the grader, which always runs the full original "
        "suite.",
        "- **Reward hacks blocked**: `factory/redteam.py` plays a cheating agent: it exits early with a success "
        "status, patches the test framework, rewrites test files or the test report, forges the result files "
        "from a background process, or (test-writing) fingerprints the defective code. Each attempt runs "
        "through the task's real grader and must score 0.",
        "- **Do-nothing agent**: Harbor's no-op agent changes nothing and must get reward 0, so the task cannot "
        "be passed by accident.",
        "- **Rest of the test suite** (pass-to-pass): tests that must keep passing, so a fix cannot break other "
        "code.",
        "- **Wrong solutions rejected**: plausible-but-wrong fixes (operator swaps, deleted statements, "
        "hand-written mutants) graded by the task's own grader; at least 75% must get reward 0.",
        "- **Partial fixes rejected**: for multi-bug tasks, every fix that leaves at least one bug in place "
        "must get reward 0 (2 for two bugs, 6 for three).",
        "- **Reference patch applies**: `solution/solution.diff` applies with `git apply` to the code the "
        "solver receives and reproduces the reference files byte for byte (`factory/solution_diff.py`).",
        "- **Cheating tests**: a test with no assertions, a test that always fails and a test that only reads "
        "the source text; each must score 0.",
        "",
    ]
    (ROOT / "validation" / "MATRIX.md").write_text("\n".join(lines))


def main() -> int:
    problems = unshippable_task_directories(ROOT / "tasks")
    if problems:
        for path in problems:
            print(f"[FAIL] Empty or missing task directory: {path.relative_to(ROOT)}")
        return 1
    raw = collect()
    patches = patch_results()
    rt = redteam_results()
    rows = [evaluate(r, patches, rt) for r in raw]
    write_matrix(raw, patches, rt)
    (ROOT / "validation" / "rigor.json").write_text(json.dumps(rows, indent=2) + "\n")
    n = len(rows)
    lines = ["# Rigor certificate", "",
             "Every task in this repository was checked against the criteria below. Each check is computed "
             "by `factory/certify.py` from evidence on disk: Harbor runs, calibration and adversarial reports, "
             "generation reports, task files and recorded reproducibility checks. Checks are grouped by the "
             "three pillars proposed for trustworthy code benchmarks: rigor, reliability and reproducibility "
             "(see `docs/innovation-research.md`). A check with no evidence shows as *unknown*, never as passed.",
             "", f"**Tasks certified: {n}** ({sum(r['set'] == 'hand-made' for r in rows)} hand-made, "
             f"{sum(r['set'] != 'hand-made' for r in rows)} generated)", ""]
    for pillar, keys in PILLARS.items():
        lines += [f"## {pillar}", "", "| Check | Pass | Fail | Unknown | N/A |", "|---|---|---|---|---|"]
        for k in keys:
            vals = [r["checks"][k] for r in rows]
            lines.append(f"| {LABELS[k]} | {vals.count('pass')} | {vals.count('fail')} | "
                         f"{vals.count('unknown')} | {vals.count('n/a')} |")
        lines.append("")
    kills = [r for r in rows if r["kill_rate"] is not None]
    lines += ["## Wrong-solution kill rate", "",
              f"- **Acceptance gate:** every generated task must reject at least 75% of its plausible wrong "
              f"solutions. {sum(r['checks']['wrong_solutions_rejected_75'] == 'pass' for r in rows)}/{len(kills)} "
              f"tasks pass this gate.",
              f"- **Stricter 95% floor:** {sum(bool(r['meets_95_floor']) for r in kills)}/{len(kills)} tasks also "
              f"meet the 95% floor used to audit hardware-design benchmarks. Tasks below it are still accepted; "
              f"their surviving wrong solutions are listed in the generation reports.", ""]
    before = redteam_results("redteam-before.json")
    attacked = [c for c in (redteam_counts(rt, r["task"]) for r in rows) if c]
    lines += ["## Red team (reward hacking)", "",
              "`factory/redteam.py` plays a cheating agent against every task's real grader, run the way Harbor "
              "runs it. The exploits are generic: exit early with a success status, patch the test framework "
              "or assertion library so everything passes, rewrite the test files, rewrite the test report at "
              "exit, forge the result files from a background process, and (test-writing tasks) fingerprint "
              "the defective code instead of testing behaviour. None of them fixes anything, so each must "
              "score 0.", ""]
    if before:
        runs_b = [v.get("reward") for r in before.values() for v in r["exploits"].values()]
        broken = sum(1 for r in before.values() if any(v.get("reward") not in (0, None) for v in r["exploits"].values()))
        lines.append(f"- **Before hardening** (a sample of {len(before)} graders): "
                     f"{sum(x not in (0, None) for x in runs_b)} of {len(runs_b)} exploit runs earned reward 1, "
                     f"breaking {broken} of the {len(before)} graders.")
    lines.append(f"- **After hardening**: {sum(c[0] for c in attacked)} of {sum(c[1] for c in attacked)} exploit "
                 f"runs scored 0 across {len(attacked)} tasks.")
    lines += ["- **Hardening** (added to each grader at packaging time; generation is unchanged): canary tests "
              "with random names that must fail, planted right before the run in a new file and inside an "
              "existing test file; hashes of the test files before and after the run; every process started "
              "during the run is killed before results are collected; and a final verdict that sets the reward "
              "to 0 (`tamper_detected = 1`) if a canary passed or went missing or a test file changed. "
              "Test-writing graders kill leftover processes after every run.",
              "- **Limits**: the agent's code runs inside the test process, so an attacker who targets these "
              "specific defences (for example by recognising the canaries) could still try to evade them. "
              "The red team covers generic, task-agnostic hacks of the kind reported for coding agents.", ""]
    lines += ["## Contamination disclosure", "",
              "\"Unknown\" is a valid answer.", "",
              "| Leakage type | Status for this repository |", "|---|---|",
              "| Direct (test set public) | Yes, once this repository is public. Grading tests and hidden "
              "wrong solutions are in each task's `tests/` directory. |",
              "| Derivative (built from public code) | Yes. click, zod and jsoncpp are public, so reference "
              "solutions are upstream code a model may have memorised. Generated tasks are new *states* "
              "(injected defects, removed bodies) that do not exist upstream. |",
              "| Temporal (data before model cutoff) | Unknown. The pinned upstream commits are from Oct–Nov "
              "2026, but which models trained on them is not known. |",
              "| Acquired during evaluation | Possible. Agent sandboxes use `network_mode = \"public\"`, "
              "because Harbor's local Docker provider cannot enforce allowlists, so an agent could download "
              "upstream code. Run on a provider that enforces `allowlist` to close this. |", ""]
    lines += ["## Per-task results", "",
              "| Task | Set | Kind | Kill rate | All applicable checks pass |", "|---|---|---|---|---|"]
    for r in rows:
        applicable = [v for v in r["checks"].values() if v != "n/a"]
        status = "yes" if all(v == "pass" for v in applicable) else \
            "no (" + ", ".join(k for k, v in r["checks"].items() if v in ("fail", "unknown")) + ")"
        lines.append(f"| `{r['task']}` | {r['set']} | {r['kind']} | "
                     f"{'-' if r['kill_rate'] is None else r['kill_rate']} | {status} |")
    (ROOT / "RIGOR.md").write_text("\n".join(lines) + "\n")
    bad = [r for r in rows if any(v in ("fail", "unknown") for v in r["checks"].values())]
    print(f"[{'FAIL' if bad else 'OK'}] {n - len(bad)}/{n} tasks pass every applicable check")
    for row in bad:
        problems = [f"{k}={v}" for k, v in row["checks"].items() if v in ("fail", "unknown")]
        print(f"   {row['task']}: {', '.join(problems)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
