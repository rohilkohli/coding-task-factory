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


def _fresh_imports():
    for m in [k for k in sys.modules if k not in _BASE]:
        del sys.modules[m]
    importlib.invalidate_caches()


def _pytest(args, plugins):
    import pytest
    _fresh_imports()
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = pytest.main(["-p", "no:cacheprovider", "-c", APP + "/pyproject.toml",
                            "--rootdir=" + APP] + args, plugins=plugins)
    return int(code), out.getvalue()


class _Picker:
    """Select the graded tests and record their outcome under the grader's test ids."""

    def __init__(self, wanted):
        self.wanted = wanted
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
            (keep if item._task_id in self.wanted else drop).append(item)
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


def grade_fix(files, f2p, p2p, hidden_tests, skip):
    """Grade a fix: files = {path: text} for the task's source files."""
    import pytest
    skip = set(skip)
    overlay(dict(files, **{HIDDEN + "/" + n: t for n, t in hidden_tests.items()}))
    f2p_run = [t for t in f2p if t not in skip]
    p2p_run = [t for t in p2p if t not in skip]
    picker = _Picker(set(f2p_run) | set(p2p_run))

    class Hook:
        @pytest.hookimpl(hookwrapper=True)
        def pytest_runtest_makereport(self, item, call):
            outcome = yield
            picker.record(item, outcome.get_result())

    args = ["-q", "--tb=short", "-rf", "--continue-on-collection-errors", "tests"]
    args += [HIDDEN + "/" + n for n in hidden_tests]
    t0 = time.time()
    _, log = _pytest(args, [picker, Hook()])
    res = picker.results
    f2p_failed = [t for t in f2p_run if res.get(t) != "passed"]
    p2p_broken = [t for t in p2p_run if res.get(t) != "passed"]
    return {
        "reward": int(bool(f2p_run) and not f2p_failed and bool(p2p_run) and not p2p_broken),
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
