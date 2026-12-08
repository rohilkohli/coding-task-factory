"""The factory's bug-injection strategy, running live in the browser.

Same steps, rules and thresholds as `factory/generate.py --strategy bug-injection`
for click, using the factory's own mutation engine (`codeops.py`, copied here
unchanged by site/build.py):

1. load:      find every function in click's source and its mutation sites
2. baseline:  run the full test suite on the original code; passing tests are the pool
3. candidate: pick a function and inject one mutation (seeded, so it can be repeated)
4. targets:   run the full suite on the changed code; tests that now fail are the
              fail-to-pass (F2P) tests, the rest of the pool is pass-to-pass (P2P).
              Rejected if no test fails ("undetected") or more than 25% fail ("too-broad")
5. wrong fixes: sample up to 6 plausible wrong fixes (another operator change or a
              deleted statement in the same function) and grade each one; the task
              is kept only if at least 75% of them score 0 ("weak-tests" otherwise)
6. package:   difficulty estimate, instruction for the agent, reference solution

Differences from the Docker pipeline, stated on the website: the baseline runs once
(the factory runs it twice to drop flaky tests), the tests a browser cannot run are
left out of the pool, and bug-report versions are not built here.
"""

import difflib
import hashlib
import itertools
import random
import re
from pathlib import Path

import runner
from codeops import find_functions, mutations_for

ADVERSARIAL = 6          # sampled wrong fixes per task (generate.py --adversarial)
MIN_WRONG_FIXES = 3      # generate.py --min-wrong-fixes
MIN_KILL_RATE = 0.75     # generate.py --min-kill-rate
MAX_F2P_FRACTION = 0.25  # generate.py --max-f2p-fraction
TEST_HINT = "Run the test suite from `/app` with `python -m pytest tests`."

_TEXTS = {}
_FNS = []
_STABLE = set()
_CANDS = {}


def sha(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8", "surrogatepass"))
        h.update(b"\0")
    return h.hexdigest()


def slug(name, limit=40):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("$", "")).strip("-")[:limit].strip("-")


def _mutable(fn):
    return [s for s in fn.sites if mutations_for(s)]


def load():
    runner.overlay({})
    files = sorted(str(p.relative_to("/app")) for p in Path("/app/src/click").glob("*.py"))
    _TEXTS.clear()
    for f in files:
        _TEXTS[f] = Path("/app", f).read_text()
    _FNS[:] = find_functions("python", Path("/app"), files)
    choices = [{"name": f.name, "file": f.file, "line": f.line, "sites": len(_mutable(f))}
               for f in _FNS if _mutable(f)]
    return {
        "files": len(files),
        "functions": len(_FNS),
        "sites": sum(len(f.sites) for f in _FNS),
        "deletions": sum(len(f.deletions) for f in _FNS),
        "choices": choices,
    }


def baseline():
    results, seconds = runner.run_suite({})
    _STABLE.clear()
    _STABLE.update(t for t, s in results.items() if s == "passed")
    return {"tests": len(results), "passing": len(_STABLE), "seconds": seconds}


def ready():
    return bool(_FNS) and bool(_STABLE)


def stable_ids():
    return sorted(_STABLE)


def restore(stable):
    """Rebuild the state after the browser restarted Python (a run hit the time limit)."""
    load()
    _STABLE.clear()
    _STABLE.update(stable)
    return len(_STABLE)


def candidate(name, seed):
    """Inject one mutation into function `name` (or a seeded random one)."""
    rng = random.Random(f"click:bug-injection:live:{seed}:{name}")
    pool = [f for f in _FNS if _mutable(f)]
    fn = next((f for f in pool if f.name == name), None) if name else rng.choice(pool)
    text = _TEXTS[fn.file]
    site = rng.choice(_mutable(fn))
    repl = rng.choice(mutations_for(site))
    new_text = text[:site.start] + repl + text[site.end:]
    desc = f"`{site.text}` -> `{repl}`" if repl else f"removed `{site.text.strip()}`"
    cid = f"click-bug-{slug(fn.name)}-{sha(fn.file, new_text)[:6]}"
    line = text.count("\n", 0, site.start) + 1
    _CANDS[cid] = {"fn": fn, "site": site, "repl": repl, "file": fn.file, "new_text": new_text,
                   "desc": desc, "line": line, "seed": seed}
    diff = "".join(difflib.unified_diff(
        text.splitlines(True), new_text.splitlines(True),
        f"a/{fn.file} (original)", f"b/{fn.file} (with the injected bug)", n=3))
    return {"id": cid, "function": fn.name, "file": fn.file, "line": line, "change": desc, "diff": diff}


def targets(cid):
    """Run the full suite on the changed code and pick the target tests."""
    c = _CANDS[cid]
    results, seconds = runner.run_suite({c["file"]: c["new_text"]})
    now = {t for t, s in results.items() if s == "passed"}
    f2p, p2p = sorted(_STABLE - now), sorted(_STABLE & now)
    c["f2p"], c["p2p"] = f2p, p2p
    reason = None
    if not f2p:
        reason = "undetected"
    elif len(f2p) > MAX_F2P_FRACTION * len(_STABLE):
        reason = "too-broad"
    return {"f2p": len(f2p), "p2p": len(p2p), "seconds": seconds, "reason": reason,
            "examples": f2p[:5]}


def _valid(text):
    import ast
    try:
        ast.parse(text)
    except SyntaxError:
        return False
    return True


def wrong_fixes(cid):
    """Sample plausible wrong fixes, exactly like generate.wrong_fixes for one bug."""
    c = _CANDS[cid]
    fn, upstream_text = c["fn"], _TEXTS[c["file"]]
    rng = random.Random(f"click:bug-injection:live:{c['seed']}:adversarial:{cid}")
    ops, dels = [], []
    for s in fn.sites:
        for repl in mutations_for(s):
            if s.start == c["site"].start and repl == c["repl"]:
                continue  # that is the injected bug itself, not a wrong fix
            new = upstream_text[:s.start] + repl + upstream_text[s.end:]
            where = "the bug's location" if s.start == c["site"].start else f"line {upstream_text.count(chr(10), 0, s.start) + 1}"
            ops.append((f"`{s.text.strip()}` -> `{repl or '(removed)'}` at {where}", new))
    for s in fn.deletions:
        new = upstream_text[:s.start] + mutations_for(s)[0] + upstream_text[s.end:]
        first = s.text.strip().splitlines()[0][:60]
        dels.append((f"deleted `{first}` (line {upstream_text.count(chr(10), 0, s.start) + 1})", new))
    rng.shuffle(ops)
    rng.shuffle(dels)
    sampled = []
    for a, b in itertools.zip_longest(ops, dels):
        for opt in (a, b):
            if opt is not None and len(sampled) < ADVERSARIAL and _valid(opt[1]):
                sampled.append(opt)
        if len(sampled) >= ADVERSARIAL:
            break
    c["wrong"] = sampled
    return {"count": len(sampled), "descriptions": [d for d, _ in sampled],
            "enough": len(sampled) >= MIN_WRONG_FIXES}


def grade_wrong_fix(cid, i):
    """Grade one wrong fix with the task's own rule; it is rejected if any target
    or pass-to-pass test fails. The target tests run first and the run stops at
    the first failure, which is all the grader needs to give 0."""
    c = _CANDS[cid]
    desc, new = c["wrong"][i]
    wanted = set(c["f2p"]) | set(c["p2p"])
    results, seconds = runner.run_suite({c["file"]: new}, wanted=wanted, first=c["f2p"],
                                        stop_at_first_failure=True)
    failed = sorted(t for t, s in results.items() if s != "passed")
    # With no failure the run went through every test, so a missing one could not
    # even be collected (e.g. an import error): the grader counts that as failing.
    missing = sorted(wanted - set(results)) if not failed else []
    rejected = bool(failed or missing)
    failed = failed or missing
    return {"description": desc, "rejected": rejected, "caught_by": failed[0] if failed else None,
            "seconds": seconds}


def _display_tests(tests, limit=5):
    out = sorted(set(tests))
    return out[:limit] + ([f"... and {len(out) - limit} more"] if len(out) > limit else [])


def _difficulty(f2p_count):
    # change_features + difficulty from generate.py, for one changed location
    score = 0  # 1 location, 1 file, 1 line
    if f2p_count <= 2:
        score += 1
    elif f2p_count >= 30:
        score -= 1
    level = "easy" if score <= 0 else "medium" if score <= 2 else "hard"
    why = (f"Static estimate (score {score}): 1 change location(s) in 1 file(s), "
           f"1 line(s) to fix or write, {f2p_count} failing test(s) as signal.")
    return level, why


def package(cid, killed):
    c = _CANDS[cid]
    failing = "\n".join(f"- `{t}`" if not t.startswith("...") else f"- {t}" for t in _display_tests(c["f2p"]))
    instruction = (
        "A regression has been introduced into the click library in `/app` "
        "(library source under `/app/src/click`). Some behaviour no longer matches what the project's own test "
        f"suite expects. These tests currently fail:\n\n{failing}\n\n"
        "Find the defect in the library source and fix it. Do not modify the tests: grading uses the "
        "original test suite, and every test that passed before the regression must still pass.\n\n"
        f"{TEST_HINT}\n")
    upstream_text = _TEXTS[c["file"]]
    solution = "".join(difflib.unified_diff(
        c["new_text"].splitlines(True), upstream_text.splitlines(True), f"a/{c['file']}", f"b/{c['file']}"))
    level, why = _difficulty(len(c["f2p"]))
    return {
        "id": cid,
        "instruction": instruction,
        "solution_diff": solution,
        "difficulty": level,
        "difficulty_explanation": why,
        "meta": {"generator": "bug-injection (live, in the browser)", "file": c["file"],
                 "function": c["fn"].name, "line": c["line"], "change": c["desc"],
                 "f2p_tests": len(c["f2p"]), "p2p_tests": len(c["p2p"]),
                 "wrong_implementations": len(c["wrong"]), "adversarial_killed": killed,
                 "seed": c["seed"], "source_commit": "08b803cf32ceb2ae6a772c62d5da42757a897d44",
                 "difficulty_explanation": why},
        "grader": {"mode": "fix",
                   "files": [{"path": c["file"], "start": c["new_text"], "reference": upstream_text}],
                   "f2p": c["f2p"], "p2p": c["p2p"], "hidden_tests": {}, "line": c["line"],
                   "browser": {"ok": True, "skip": [], "f2p_in_browser": len(c["f2p"]),
                               "p2p_in_browser": len(c["p2p"]), "p2p_docker_only": 0}},
    }
