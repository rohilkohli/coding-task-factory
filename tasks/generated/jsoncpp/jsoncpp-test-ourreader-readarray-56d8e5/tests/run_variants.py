"""Run a regression-test program (C++) against several implementations and grade it.

Implementations ("variants") live in --variants, one directory each, holding
only the files that differ from the pristine repository in /app:
  reference/   (empty) the correct implementation
  buggy/       the implementation with the injected defect
  wrong_*/     plausible-but-wrong implementations (hidden from the agent)

The test program is compiled once (`g++ -std=c++17 -O1 -Iinclude
-Isrc/test_lib_json`) and linked, per variant, with the jsontest harness and
the library: the precompiled reference objects in /opt/ref, except for the
source files the variant changes, which are recompiled. The program passes if
it exits with status 0. It runs from a copy of the variant's src/lib_json, so
a program that reads the source text sees the variant's source.

A test program earns reward 1 only if it
  * passes on the reference implementation        (valid),
  * fails on the defective implementation         (detects the defect), and
  * fails on at least min_rigor of the wrong ones (rigorous, not "lax").

Usage:
  run_variants.py --test FILE --variants DIR --config rigor.json --out DIR
  run_variants.py --tests-dir DIR ...   (grade several candidate files; screening)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

APP = Path("/app")
REF = Path("/opt/ref")
LIBRARY = ("json_reader", "json_value", "json_writer")
CXX = ["g++", "-std=c++17", "-O1", f"-I{APP / 'include'}", f"-I{APP / 'src' / 'test_lib_json'}"]


def _pids() -> set[int]:
    return {int(d) for d in os.listdir("/proc") if d.isdigit()}


def _kill_new(before: set[int]) -> None:
    """Kill processes started during a run (e.g. a background process left by the
    test that tries to overwrite the result files later)."""
    me = os.getpid()
    for _ in range(20):
        new = _pids() - before - {me}
        if not new:
            return
        for pid in new:
            try:
                os.kill(pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
        time.sleep(0.05)


def run_one(test_obj: Path | None, variant: Path, timeout: int = 60) -> str:
    if test_obj is None:
        return "build-failure"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(APP / "src" / "lib_json", work / "src" / "lib_json")
        objects = []
        for name in LIBRARY:
            changed = variant / "src" / "lib_json" / f"{name}.cpp"
            if changed.exists():
                shutil.copy2(changed, work / "src" / "lib_json" / f"{name}.cpp")
                obj = work / f"{name}.o"
                proc = subprocess.run([*CXX, "-c", str(work / "src" / "lib_json" / f"{name}.cpp"), "-o", str(obj)],
                                      capture_output=True)
                if proc.returncode != 0:
                    return "failed"  # the variant itself does not build
                objects.append(obj)
            else:
                objects.append(REF / f"{name}.o")
        binary = work / "regression"
        if subprocess.run(["g++", str(test_obj), str(REF / "jsontest.o"), *map(str, objects), "-o", str(binary)],
                          capture_output=True).returncode != 0:
            return "build-failure"
        before = _pids()
        try:
            proc = subprocess.run([str(binary)], cwd=work, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return "timeout"
        finally:
            _kill_new(before)
    return "passed" if proc.returncode == 0 else "failed"


def compile_test(test_file: Path, workdir: Path) -> Path | None:
    obj = workdir / f"{test_file.stem}.o"
    proc = subprocess.run([*CXX, "-c", str(test_file), "-o", str(obj)], capture_output=True)
    return obj if proc.returncode == 0 else None


def grade(test_file: Path, variants: Path, min_rigor: float) -> tuple[dict, dict]:
    names = sorted(p.name for p in variants.iterdir() if p.is_dir())
    wrong = [n for n in names if n.startswith("wrong_")]
    if not test_file.exists():
        return {}, {"reward": 0, "valid": 0, "detects_bug": 0, "rigor": 0.0,
                    "wrong_implementations": len(wrong), "wrong_rejected": 0}
    with tempfile.TemporaryDirectory() as tmp:
        test_obj = compile_test(test_file, Path(tmp))
        status = {name: run_one(test_obj, variants / name) for name in names}
    rejected = sum(status[n] != "passed" for n in wrong)
    valid = status.get("reference") == "passed"
    detects = status.get("buggy") in ("failed", "timeout")
    rigor = rejected / len(wrong) if wrong else 0.0
    reward = int(valid and detects and rigor >= min_rigor)
    return status, {"reward": reward, "valid": int(valid), "detects_bug": int(detects), "rigor": round(rigor, 4),
                    "wrong_implementations": len(wrong), "wrong_rejected": rejected}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", type=Path)
    ap.add_argument("--tests-dir", type=Path)
    ap.add_argument("--variants", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    min_rigor = json.loads(args.config.read_text())["min_rigor"]
    args.out.mkdir(parents=True, exist_ok=True)
    if args.tests_dir:  # screening: grade several candidate test programs
        out = {}
        for f in sorted(args.tests_dir.glob("*.cpp")):
            status, scores = grade(f, args.variants, min_rigor)
            out[f.stem] = {"status": status, **scores}
        (args.out / "screening.json").write_text(json.dumps(out, indent=1))
        return
    status, scores = grade(args.test, args.variants, min_rigor)
    (args.out / "results.json").write_text(json.dumps(status, indent=1))
    (args.out / "reward.json").write_text(json.dumps(scores))
    print(json.dumps(scores))


if __name__ == "__main__":
    main()
