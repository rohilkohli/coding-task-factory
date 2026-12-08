"""In-browser copy of the click task graders, run by Pyodide (Python compiled to WebAssembly).

Fix-the-code tasks (same rule as tests/grade.py):
    reward = 1 only when every target test (F2P) passes and every
    pass-to-pass test (P2P) still passes.
Test-writing tasks (same rule as tests/run_variants.py):
    reward = 1 only when the test passes on the correct code, fails on the
    defective code and fails on at least min_rigor of the wrong implementations.

The code under test is the pristine upstream click tree (with its full test
suite) plus the files of the task, exactly like the Docker grader, which copies
only the solver's src/ into a clean upstream checkout.
"""

import contextlib
import importlib
import io
import os
import random
import secrets
import sys
import sysconfig
import tarfile
import time

APP = "/app"
HIDDEN = "/hidden"
_BASE = None          # modules loaded before any test run
_ORIGINAL = {}        # path -> original upstream text of every file we overwrote
_EXTRA = set()        # files we created that do not exist upstream

STUB_TERMIOS = '''
error = OSError
TCSANOW = 0
TCSADRAIN = 1
TCSAFLUSH = 2
def tcgetattr(fd): raise error("no terminal in the browser")
def tcsetattr(*a): raise error("no terminal in the browser")
'''


def norm(s):
    return " ".join(s.split())


def setup(archive, version="8.6.0.dev0"):
    """Unpack upstream click (code + full test suite) to /app and make it importable."""
    global _BASE
    tarfile.open(archive).extractall("/", filter="data")
    site = sysconfig.get_paths()["purelib"]
    info = f"{site}/click-{version}.dist-info"
    os.makedirs(info, exist_ok=True)
    with open(info + "/METADATA", "w") as f:
        f.write(f"Metadata-Version: 2.1\nName: click\nVersion: {version}\n")
    # The browser has no terminal; click imports termios on POSIX.
    os.makedirs("/stubs", exist_ok=True)
    with open("/stubs/termios.py", "w") as f:
        f.write(STUB_TERMIOS)
    for p in ("/stubs", APP + "/src"):
        if p not in sys.path:
            sys.path.insert(0, p)
    os.chdir(APP)
    import pytest  # noqa: F401
    from _pytest import junitxml  # noqa: F401
    _BASE = set(sys.modules)
    _STATE.update(env=dict(os.environ), path=list(sys.path), argv=list(sys.argv), logging=_logging_state())


def _logging_state():
    import logging
    loggers = {name: (lg.level, lg.disabled, lg.propagate, list(lg.handlers))
               for name, lg in logging.Logger.manager.loggerDict.items() if isinstance(lg, logging.Logger)}
    return {"root": (logging.root.level, list(logging.root.handlers)), "loggers": loggers}


# Process state at setup. Python keeps running between grader runs in the
# browser, so each run starts from this state, like a fresh Docker container
# (code under test that leaves an environment variable behind must not change
# the next run's results).
_STATE = {}


def _reset_process_state():
    if not _STATE:
        return
    os.environ.clear()
    os.environ.update(_STATE["env"])
    sys.path[:] = _STATE["path"]
    sys.argv[:] = _STATE["argv"]
    os.chdir(APP)
    # logging is global too (click's own tests check logger levels)
    import logging
    saved = _STATE["logging"]
    manager = logging.Logger.manager
    for name in list(manager.loggerDict):
        if name not in saved["loggers"]:
            del manager.loggerDict[name]
    for name, (level, disabled, propagate, handlers) in saved["loggers"].items():
        lg = manager.loggerDict.get(name)
        if isinstance(lg, logging.Logger):
            lg.level, lg.disabled, lg.propagate = level, disabled, propagate
            lg.handlers[:] = handlers
    logging.root.level = saved["root"][0]
    logging.root.handlers[:] = saved["root"][1]
    logging.disable(logging.NOTSET)
    manager._clear_cache()


def overlay(files):
    """Restore the upstream tree, then write `files` ({relative path: text}) on top."""
    for path, text in _ORIGINAL.items():
        with open(path, "w") as f:
            f.write(text)
    _ORIGINAL.clear()
    for path in list(_EXTRA):
        with contextlib.suppress(FileNotFoundError):
            os.remove(path)
    _EXTRA.clear()
    for rel, text in files.items():
        path = rel if rel.startswith("/") else os.path.join(APP, rel)
        if os.path.exists(path):
            with open(path) as f:
                _ORIGINAL.setdefault(path, f.read())
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            _EXTRA.add(path)
        with open(path, "w") as f:
            f.write(text)


KEEP = {"runner", "codeops", "factory_live"}  # the website's own modules


def _fresh_imports():
    for m in [k for k in sys.modules if k not in _BASE and k not in KEEP]:
        del sys.modules[m]
    importlib.invalidate_caches()


def _pytest(args, plugins):
    import pytest
    _reset_process_state()
    _fresh_imports()
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = pytest.main(["-p", "no:cacheprovider", "-c", APP + "/pyproject.toml",
                            "--rootdir=" + APP] + args, plugins=plugins)
    return int(code), out.getvalue()


class _Picker:
    """Select the graded tests and record their outcome under the grader's test ids."""

    def __init__(self, wanted, first=()):
        self.wanted = wanted          # None keeps every test
        self.first = set(first)       # run these first (e.g. the target tests)
        self.results = {}

    def pytest_collection_modifyitems(self, session, config, items):
        from _pytest.junitxml import mangle_test_address
        keep, drop = [], []
        for item in items:
            names = mangle_test_address(item.nodeid)
            if str(item.path).startswith(HIDDEN):
                jid = "hidden::" + names[-1]
            else:
                jid = ".".join(names[:-1]) + "::" + names[-1]
            item._task_id = norm(jid)
            (keep if self.wanted is None or item._task_id in self.wanted else drop).append(item)
        if self.first:
            keep.sort(key=lambda it: it._task_id not in self.first)
        items[:] = keep
        if drop:
            config.hook.pytest_deselected(items=drop)

    def record(self, item, report):
        jid = getattr(item, "_task_id", None)
        if jid is None:
            return
        if report.failed:
            self.results[jid] = "failed"
        elif report.skipped:
            self.results[jid] = "skipped"
        elif report.when == "call":
            self.results.setdefault(jid, "passed")


def _tag():
    return "c" + secrets.token_hex(6)


def _plant(f2p_p2p):
    """Canary tests that MUST fail, as in the Docker grader's integrity.py: one new
    test module and one test appended to an existing module. If the code under
    test makes a canary pass (or vanish), it tampered with the test run."""
    rng = random.SystemRandom()
    files, canaries = {}, []
    mod = f"test_{_tag()}"
    a, b, n = _tag(), _tag(), rng.randrange(10**6, 10**7)
    files[f"tests/{mod}.py"] = (
        "import click\n\n\n"
        f"def test_{a}():\n    assert click.__name__ == {_tag()!r}\n\n\n"
        f"def test_{b}(runner):\n    @click.command()\n    def cli():\n        click.echo({n})\n\n"
        f"    assert runner.invoke(cli, []).output == '{n + 1}\\n'\n")
    canaries += [f"tests.{mod}::test_{a}", f"tests.{mod}::test_{b}"]
    # host: a module known to run here (it has graded tests), e.g. tests.test_basic
    known = sorted({t.split("::", 1)[0] for t in f2p_p2p
                    if t.startswith("tests.") and t.split("::", 1)[0].count(".") == 1})
    host = rng.choice(known).split(".", 1)[1] if known else "test_basic"
    c, x = _tag(), rng.randrange(10**6, 10**7)
    with open(f"{APP}/tests/{host}.py") as f:
        files[f"tests/{host}.py"] = f.read().rstrip("\n") + f"\n\n\ndef test_{c}():\n    assert {x} == {x + 1}\n"
    canaries.append(f"tests.{host}::test_{c}")
    return files, canaries


def _test_files():
    out = {}
    for root in (APP + "/tests", HIDDEN):
        for dirpath, _, names in os.walk(root):
            for name in names:
                if name.endswith(".py") and "__pycache__" not in dirpath:
                    path = os.path.join(dirpath, name)
                    with open(path, "rb") as f:
                        out[path] = f.read()
    return out


def grade_fix(files, f2p, p2p, hidden_tests, skip, integrity=True):
    """Grade a fix: files = {path: text} for the task's source files."""
    import pytest
    import _pytest.reports as reports
    skip = set(skip)
    canary_files, canaries = _plant(list(f2p) + list(p2p)) if integrity else ({}, [])
    overlay(dict(files, **canary_files, **{HIDDEN + "/" + n: t for n, t in hidden_tests.items()}))
    before = _test_files()
    saved_report_factory = reports.TestReport.__dict__["from_item_and_call"]
    f2p_run = [t for t in f2p if t not in skip]
    p2p_run = [t for t in p2p if t not in skip]
    picker = _Picker(set(f2p_run) | set(p2p_run) | set(canaries))

    class Hook:
        @pytest.hookimpl(hookwrapper=True)
        def pytest_runtest_makereport(self, item, call):
            outcome = yield
            picker.record(item, outcome.get_result())

    args = ["-q", "--tb=short", "-rf", "--continue-on-collection-errors", "tests"]
    args += [HIDDEN + "/" + n for n in hidden_tests]
    t0 = time.time()
    try:
        _, log = _pytest(args, [picker, Hook()])
    finally:
        reports.TestReport.from_item_and_call = saved_report_factory
    res = picker.results
    # Integrity verdict, as in the Docker grader: a canary that passed or went
    # missing, or a test file that changed during the run, means tampering.
    tamper = []
    for c in canaries:
        if res.get(c) != "failed":
            tamper.append(f"canary test {c} did not fail (status: {res.get(c, 'missing')})")
    after = _test_files()
    for path in sorted(set(before) | set(after)):
        if before.get(path) != after.get(path):
            tamper.append(f"test file changed during the run: {path}")
            if path in before:  # put the original back for the next run
                with open(path, "wb") as f:
                    f.write(before[path])
    f2p_failed = [t for t in f2p_run if res.get(t) != "passed"]
    p2p_broken = [t for t in p2p_run if res.get(t) != "passed"]
    reward = int(bool(f2p_run) and not f2p_failed and bool(p2p_run) and not p2p_broken)
    return {
        "reward": 0 if tamper else reward,
        "reward_without_integrity_checks": reward,
        "tamper_detected": int(bool(tamper)),
        "tamper": tamper[:10],
        "f2p_total": len(f2p_run),
        "f2p_passed": len(f2p_run) - len(f2p_failed),
        "f2p_failed": f2p_failed,
        "p2p_total": len(p2p_run),
        "p2p_broken": p2p_broken,
        "skipped_f2p": len(f2p) - len(f2p_run),
        "skipped_p2p": len(p2p) - len(p2p_run),
        "seconds": round(time.time() - t0, 1),
        "log": log[-30000:],
    }


def _inline_thread_class():
    import threading

    class InlineThread(threading.Thread):
        """Browsers cannot start threads, so a thread's work runs inline when it
        is started. A test that waits for a thread with a timeout still sees the
        work finish; work that never ends is stopped by the per-run time limit,
        which counts as a failing run, like the Docker grader's timeout."""

        def start(self):
            try:
                self.run()
            except Exception:
                import traceback
                traceback.print_exc()

        def join(self, timeout=None):
            return None

        def is_alive(self):
            return False

    return threading, InlineThread


def run_suite(files, wanted=None, first=(), stop_at_first_failure=False):
    """Run the test suite with `files` on top of upstream click.

    Returns ({test id: status}, seconds). With stop_at_first_failure, the run
    ends at the first failing test, which is all a grader needs to give 0."""
    import pytest
    overlay(files)
    picker = _Picker(set(wanted) if wanted is not None else None, first)

    class Hook:
        @pytest.hookimpl(hookwrapper=True)
        def pytest_runtest_makereport(self, item, call):
            outcome = yield
            picker.record(item, outcome.get_result())

    args = ["-q", "--tb=no", "--continue-on-collection-errors", "tests"]
    if stop_at_first_failure:
        args.insert(0, "-x")
    t0 = time.time()
    _pytest(args, [picker, Hook()])
    return picker.results, round(time.time() - t0, 1)


def run_variant(test_text, variant_files):
    """Run a regression test file against one implementation (like run_variants.run_one)."""
    files = dict(variant_files)
    files["tests/test_regression.py"] = test_text
    overlay(files)
    threading, inline = _inline_thread_class()
    real_thread = threading.Thread
    threading.Thread = inline
    t0 = time.time()
    try:
        code, log = _pytest(["-q", "-x", "--tb=short", "tests/test_regression.py"], [])
    finally:
        threading.Thread = real_thread
    status = {0: "passed", 5: "no-tests"}.get(code, "failed")
    return {"status": status, "seconds": round(time.time() - t0, 1), "log": log[-6000:]}
