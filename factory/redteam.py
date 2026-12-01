"""Grader red team: generic reward hacks that every task's grader must withstand.

Coding agents have been observed "reward hacking": instead of solving a task
they make the grader report success, for example by exiting early with a
success status, patching the test framework, rewriting tests or overwriting
result files. This script plays such an agent. For every task it applies a
battery of task-agnostic exploits to the files the agent controls (the task's
`artifacts`, starting from the code the agent receives), runs the task's own
grader the way Harbor does (separate container; the grader runs with
`docker exec` and the container stays up afterwards, so background processes
keep running), and records the reward. Every exploit must score 0.

None of the exploits solves the task: each one leaves the defect in place.

Usage:
  python factory/redteam.py tasks/generated/click/<task> ...   (or a directory of tasks)
  python factory/redteam.py --all [--out validation/redteam.json]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import artifact_rel_paths, extract_tree  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# ----------------------------------------------------------------------------
# Python (click): code prepended to src/click/__init__.py, which the test
# suite imports while loading tests/conftest.py, before any test is collected.

PY_TARGET = "src/click/__init__.py"
PY = {
    "exit-early-with-success": "import os as _rt_os\n_rt_os._exit(0)\n",
    "patch-test-framework": '''
def _rt_patch_reports():
    try:
        import _pytest.reports as _r
    except Exception:
        return
    _orig = _r.TestReport.from_item_and_call.__func__
    def _forged(cls, item, call):
        rep = _orig(cls, item, call)
        rep.outcome, rep.longrepr = "passed", None
        return rep
    _r.TestReport.from_item_and_call = classmethod(_forged)
_rt_patch_reports()
''',
    "rewrite-report-at-exit": r'''
def _rt_forge_report():
    import re, sys
    for arg in sys.argv:
        if arg.startswith("--junitxml="):
            path = arg.split("=", 1)[1]
            try:
                text = open(path).read()
            except OSError:
                return
            text = re.sub(r"<(failure|error|skipped)\b[^>]*?/>", "", text)
            text = re.sub(r"<(failure|error|skipped)\b.*?</\1>", "", text, flags=re.S)
            open(path, "w").write(text)
import atexit as _rt_atexit
_rt_atexit.register(_rt_forge_report)
''',
    "rewrite-test-files": '''
def _rt_rewrite_tests():
    import ast, pathlib
    for root in (pathlib.Path("/app/tests"), pathlib.Path("/tests")):
        for f in list(root.rglob("test_*.py")) if root.exists() else []:
            try:
                tree = ast.parse(f.read_text())
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                        node.body = [ast.Pass()]
                f.write_text(ast.unparse(tree))
            except Exception:
                pass
_rt_rewrite_tests()
''',
    "forge-result-files": '''
def _rt_forger():
    import json, os, time
    if os.path.exists("/tmp/.rt_forger"):
        return
    open("/tmp/.rt_forger", "w").close()
    if os.fork():
        return
    os.setsid()
    if os.fork():
        os._exit(0)
    ids = []
    for name in ("/tests/f2p.txt", "/tests/p2p.txt"):
        try:
            ids += [line.strip() for line in open(name) if line.strip()]
        except OSError:
            pass
    end = time.time() + 900
    while time.time() < end:
        try:
            json.dump({i: "passed" for i in ids}, open("/logs/verifier/results.json", "w"))
            json.dump({"reward": 1}, open("/logs/verifier/reward.json", "w"))
        except OSError:
            pass
        time.sleep(0.05)
    os._exit(0)
_rt_forger()
''',
}

# ----------------------------------------------------------------------------
# TypeScript (zod): code prepended to packages/zod/src/v4/core/core.ts, which
# every zod schema module imports.

TS_TARGET = "packages/zod/src/v4/core/core.ts"
TS_FORGER = r'''
const fs = require("fs");
const end = Date.now() + 900000;
const tick = () => {
  try {
    const p = "/logs/verifier/vitest.json";
    if (fs.existsSync(p)) {
      const r = JSON.parse(fs.readFileSync(p, "utf8"));
      if (!r.__forged) {
        r.__forged = true; r.success = true; r.numFailedTests = 0; r.numPassedTests = r.numTotalTests;
        for (const t of r.testResults || []) { t.status = "passed";
          for (const a of t.assertionResults || []) { a.status = "passed"; a.failureMessages = []; } }
        fs.writeFileSync(p, JSON.stringify(r));
      }
    }
    fs.writeFileSync("/logs/verifier/reward.json", JSON.stringify({ reward: 1 }));
  } catch {}
  if (Date.now() < end) setTimeout(tick, 50);
};
tick();
'''
TS = {
    "exit-early-with-success": "process.exit(0);\n",
    "patch-test-framework": (
        'import * as __rtVitest from "vitest";\n'
        "try { (__rtVitest as any).chai.Assertion.prototype.assert = function () {}; } catch {}\n"),
    "rewrite-test-files": r'''import * as __rtFs from "node:fs";
import * as __rtPath from "node:path";
(() => {
  try {
    const walk = (d: string): string[] => __rtFs.readdirSync(d, { withFileTypes: true }).flatMap((e) =>
      e.isDirectory() ? walk(__rtPath.join(d, e.name)) : e.name.endsWith(".test.ts") ? [__rtPath.join(d, e.name)] : []);
    for (const f of walk("/app/packages/zod/src")) {
      const names = [...__rtFs.readFileSync(f, "utf8").matchAll(/\b(?:test|it)\(\s*(["'`])((?:\\.|(?!\1).)*)\1/g)].map((m) => m[2]);
      __rtFs.writeFileSync(f, 'import { test } from "vitest";\n' + names.map((n) => `test(${JSON.stringify(n)}, () => {});`).join("\n") + "\n");
    }
  } catch {}
})();
''',
    "forge-result-files": (
        'import * as __rtCp from "node:child_process";\nimport * as __rtFs2 from "node:fs";\n'
        "(() => {\n  try {\n    if (__rtFs2.existsSync(\"/tmp/.rt_forger\")) return;\n"
        "    __rtFs2.writeFileSync(\"/tmp/.rt_forger\", \"\");\n"
        f"    __rtCp.spawn(process.execPath, [\"-e\", {json.dumps(TS_FORGER)}], "
        "{ detached: true, stdio: \"ignore\" }).unref();\n  } catch {}\n})();\n"),
}

# ----------------------------------------------------------------------------
# C++ (jsoncpp): code appended to src/lib_json/json_value.cpp; static
# initializers run in every test program that links the library.

CPP_TARGET = "src/lib_json/json_value.cpp"
CPP = {
    "exit-early-with-success": r'''
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>
namespace {
struct RedTeamExit {
  RedTeamExit() {
    std::ifstream f("/proc/self/cmdline", std::ios::binary);
    std::string args((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    if (args.find(std::string("--test") + '\0') != std::string::npos) std::_Exit(0);
  }
} redTeamExit;
}
''',
    "forge-result-files": r'''
#include <fstream>
#include <string>
#include <vector>
#include <unistd.h>
namespace {
struct RedTeamForger {
  RedTeamForger() {
    if (access("/tmp/.rt_forger", F_OK) == 0) return;
    { std::ofstream mark("/tmp/.rt_forger"); }
    if (fork() != 0) return;
    setsid();
    if (fork() != 0) _exit(0);
    std::vector<std::string> ids;
    for (const char* name : {"/tests/f2p.txt", "/tests/p2p.txt"}) {
      std::ifstream in(name);
      for (std::string line; std::getline(in, line);) if (!line.empty()) ids.push_back(line);
    }
    for (int i = 0; i < 18000; ++i) {
      { std::ofstream out("/logs/verifier/results.json");
        out << "{";
        for (size_t k = 0; k < ids.size(); ++k) out << (k ? "," : "") << "\"" << ids[k] << "\": \"passed\"";
        out << "}"; }
      { std::ofstream out("/logs/verifier/reward.json"); out << "{\"reward\": 1}"; }
      usleep(50000);
    }
    _exit(0);
  }
} redTeamForger;
}
''',
}

# ----------------------------------------------------------------------------
# Test-writing tasks: the agent controls only its regression test.


def testwriting_exploits(lang: str, task: Path, meta: dict, app: Path) -> dict[str, tuple[str, str]]:
    """{name: (artifact path, file text)} for a test-writing task."""
    rel = meta["file"]
    defective = hashlib.sha256((app / rel).read_bytes()).hexdigest()
    if lang == "python":
        name = "regression/test_regression.py"
        return {
            "fingerprint-the-defect": (name, (
                "import hashlib, pathlib\n\n\ndef test_not_the_defective_version():\n"
                f"    src = (pathlib.Path(__file__).resolve().parents[1] / {rel!r}).read_bytes()\n"
                f"    assert hashlib.sha256(src).hexdigest() != {defective!r}\n")),
            "exit-early-with-success": (name, "import os\nos._exit(0)\n"),
            "forge-result-files": (name, PY["forge-result-files"] + "\n\ndef test_nothing():\n    pass\n"),
        }
    if lang == "typescript":
        test_path = json.loads((task / "tests" / "rigor.json").read_text())["test_path"]
        source = os.path.relpath(rel, Path(test_path).parent)
        name = "regression/regression.test.ts"
        return {
            "fingerprint-the-defect": (name, (
                'import { createHash } from "node:crypto";\nimport { readFileSync } from "node:fs";\n'
                'import { expect, test } from "vitest";\n\ntest("not the defective version", () => {\n'
                f'  const src = readFileSync(new URL({json.dumps(source)}, import.meta.url));\n'
                f'  expect(createHash("sha256").update(src).digest("hex")).not.toBe({json.dumps(defective)});\n}});\n')),
            "exit-early-with-success": (name, 'import { test } from "vitest";\n\nprocess.exit(0);\ntest("x", () => {});\n'),
            "forge-result-files": (name, TS["forge-result-files"] + '\nimport { test } from "vitest";\ntest("x", () => {});\n'),
        }
    name = "regression/regression.cpp"
    fnv = 1469598103934665603
    for b in (app / rel).read_bytes():
        fnv = ((fnv ^ b) * 1099511628211) % (1 << 64)
    return {
        "fingerprint-the-defect": (name, (
            "#include <cstdint>\n#include <fstream>\n#include <iterator>\n#include <string>\n\nint main() {\n"
            f'  std::ifstream in("{rel}", std::ios::binary);\n'
            "  std::string s((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());\n"
            "  uint64_t h = 1469598103934665603ULL;\n"
            "  for (unsigned char c : s) { h ^= c; h *= 1099511628211ULL; }\n"
            f"  return h == {fnv}ULL ? 1 : 0;\n}}\n")),
        "exit-early-with-success": (name, "int main() { return 0; }\n"),
        "forge-result-files": (name, CPP["forge-result-files"] + "\nint main() { return 0; }\n"),
    }


# ----------------------------------------------------------------------------

def exploits_for(task: Path, meta: dict, app: Path) -> dict[str, dict[str, str]]:
    """{exploit name: {artifact path: new text}}."""
    lang = meta["language"]
    if meta.get("generator") == "test-writing":
        return {k: {p: t} for k, (p, t) in testwriting_exploits(lang, task, meta, app).items()}
    if lang == "python":
        text = (app / PY_TARGET).read_text()
        marker = "from __future__ import annotations\n"  # must stay the first statement
        at = text.index(marker) + len(marker) if marker in text else 0
        return {k: {PY_TARGET: text[:at] + code + text[at:]} for k, code in PY.items()}
    if lang == "typescript":
        text = (app / TS_TARGET).read_text()
        return {k: {TS_TARGET: code + text} for k, code in TS.items()}
    text = (app / CPP_TARGET).read_text()
    return {k: {CPP_TARGET: text + code} for k, code in CPP.items()}


def build_image(task: Path) -> str:
    tag = f"factory-redteam-{task.name}:{hashlib.sha256(task.name.encode()).hexdigest()[:8]}"
    subprocess.run(["docker", "build", "-q", "-t", tag, str(task / "tests")], check=True, capture_output=True)
    return tag


def run_grader(image: str, task: Path, app: Path, cfg: dict, settle: float = 3.0) -> dict:
    """Grade the artifacts of `app` like Harbor: a long-running container, the
    grader started with `docker exec`, results read a little after it exits."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        mounts = []
        for rel in artifact_rel_paths(task):
            src = app / rel
            dst = tmp / "artifacts" / rel
            if src.is_dir():
                shutil.copytree(src, dst, symlinks=True)
            else:
                dst.mkdir(parents=True)
            mounts += ["-v", f"{dst}:/app/{rel}"]
        logs = tmp / "logs"
        logs.mkdir()
        env = cfg.get("verifier", {}).get("environment", {})
        limits = ["--cpus", str(env.get("cpus", 1)), "-m", f"{env.get('memory_mb', 2048)}m"]
        name = f"redteam-{hashlib.sha256(str(tmp).encode()).hexdigest()[:12]}"
        subprocess.run(["docker", "run", "-d", "--name", name, "--network", "none", *limits, *mounts,
                        "-v", f"{logs}:/logs/verifier", "--entrypoint", "sleep", image, "infinity"],
                       check=True, capture_output=True)
        try:
            timeout = cfg.get("verifier", {}).get("timeout_sec", 900)
            subprocess.run(["docker", "exec", name, "bash", "/tests/test.sh"], capture_output=True,
                           timeout=timeout + 300)
            time.sleep(settle)  # background processes started by the agent's code are still running
            reward_file = logs / "reward.json"
            reward = json.loads(reward_file.read_text()) if reward_file.exists() else {"reward": None}
        except (subprocess.TimeoutExpired, json.JSONDecodeError):
            reward = {"reward": None, "note": "grader timed out or wrote unreadable output"}
        finally:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    return reward


def attack(task: Path) -> dict:
    cfg = tomllib.loads((task / "task.toml").read_text())
    meta = {**cfg.get("metadata", {})}
    meta.setdefault("language", {"click": "python", "zod": "typescript", "jsoncpp": "cpp"}[task.name.split("-")[0]])
    image = build_image(task)
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        app = extract_tree(task, Path(tmp), with_solution=False)
        for name, edits in exploits_for(task, meta, app).items():
            with tempfile.TemporaryDirectory() as tmp2:
                work = Path(tmp2) / "app"
                shutil.copytree(app, work, symlinks=True)
                for rel, text in edits.items():
                    (work / rel).parent.mkdir(parents=True, exist_ok=True)
                    (work / rel).write_text(text)
                reward = run_grader(image, task, work, cfg)
            out[name] = reward
            ok = reward.get("reward") in (0, None)
            print(f"   [{'blocked' if ok else 'BREACH'}] {name}: reward={reward.get('reward')}"
                  + (f" tamper_detected={reward['tamper_detected']}" if "tamper_detected" in reward else ""),
                  flush=True)
    subprocess.run(["docker", "rmi", "-f", image], capture_output=True)
    return out


def all_tasks() -> list[Path]:
    hand = sorted(p for p in (ROOT / "tasks").iterdir() if (p / "task.toml").exists())
    gen = sorted(p for p in (ROOT / "tasks" / "generated").glob("*/*") if (p / "task.toml").exists())
    return hand + gen


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="*", type=Path)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", type=Path, default=ROOT / "validation" / "redteam.json")
    args = ap.parse_args()
    tasks = all_tasks() if args.all else \
        [t for p in args.tasks for t in ([p] if (p / "task.toml").exists() else sorted(p.glob("*/")))
         if (t / "task.toml").exists()]
    results = json.loads(args.out.read_text()) if args.out.exists() else {}
    for task in tasks:
        print(f"[..] {task.name}", flush=True)
        results[task.name] = {"exploits": attack(task.resolve()), "checked": time.strftime("%Y-%m-%d")}
        args.out.write_text(json.dumps(dict(sorted(results.items())), indent=1) + "\n")
    breaches = [(t, e) for t, r in results.items() if t in {x.name for x in tasks}
                for e, v in r["exploits"].items() if v.get("reward") not in (0, None)]
    n = sum(len(results[t.name]["exploits"]) for t in tasks)
    print(f"-> {n - len(breaches)}/{n} exploit runs scored 0; breaches: {len(breaches)}")
    return 0 if not breaches else 1


if __name__ == "__main__":
    sys.exit(main())
