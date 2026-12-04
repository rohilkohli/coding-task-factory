"""Fast unit tests for the factory itself (no Docker, no network).

They cover the parts the factory's guarantees rest on: mutations never touch
strings or comments, archives and patches are deterministic and exact, bug
reports never leak the fix, the grader integrity verdict, and the red-team
exploits are well-formed.

Run: python3 -m pytest factory/tests -q
"""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

import pytest

FACTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FACTORY))

import certify  # noqa: E402
import codeops  # noqa: E402
import generate  # noqa: E402
import issue  # noqa: E402
import redteam  # noqa: E402
import testwriting  # noqa: E402
from common import file_diff  # noqa: E402


def load_integrity():
    spec = importlib.util.spec_from_file_location("integrity", FACTORY / "templates" / "common" / "integrity.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------------------
# Mutation sites


def test_python_sites_skip_strings_and_comments(tmp_path):
    (tmp_path / "m.py").write_text(
        'def f(a, b):\n'
        '    s = "a < b and c"  # a < b or d\n'
        '    return a < b\n')
    (fn,) = codeops.find_functions("python", tmp_path, ["m.py"])
    text = (tmp_path / "m.py").read_text()
    ops = [s for s in fn.sites if s.kind == "op"]
    assert [s.text for s in ops] == ["<"]
    assert text.rfind("a < b") < ops[0].start  # the one in `return`, not in the string or comment


def test_cpp_sites_skip_strings_and_comments(tmp_path):
    (tmp_path / "m.cpp").write_text(
        'int f(int a, int b) {\n'
        '  const char* s = "a < b && c"; // a < b || d\n'
        '  /* a == b */\n'
        '  return a < b;\n'
        '}\n')
    (fn,) = codeops.find_functions("cpp", tmp_path, ["m.cpp"])
    assert [s.text for s in fn.sites if s.kind == "op"] == ["<"]


def test_overlapping_edits_are_rejected():
    texts = {"a.py": "abcdef"}
    edits = [generate.Edit("a.py", 0, 3, "X"), generate.Edit("a.py", 2, 4, "Y")]
    with pytest.raises(ValueError):
        generate.apply_edits(texts, edits)


def test_edits_apply_back_to_front():
    out = generate.apply_edits({"a.py": "a < b and c"},
                               [generate.Edit("a.py", 2, 3, "<="), generate.Edit("a.py", 6, 9, "or")])
    assert out["a.py"] == "a <= b or c"


@pytest.mark.parametrize("strategy, targets, minimum, reason", [
    ("function-removal", 0, 3, "too-few-target-tests"),
    ("function-removal", 2, 3, "too-few-target-tests"),
    ("function-removal", 3, 3, None),
    ("function-removal", 3, 4, "too-few-target-tests"),
    ("function-removal", 1, 1, None),
    ("bug-injection", 1, 3, None),
    ("bug-injection", 0, 3, "undetected"),
    ("multi-bug", 26, 3, "too-broad"),
])
def test_target_test_rejection(strategy, targets, minimum, reason):
    assert generate.target_test_rejection(strategy, targets, 100, minimum, 0.25) == reason


def test_published_function_removals_have_enough_target_tests():
    for config in (FACTORY.parent / "tasks/generated").glob("*/*/task.toml"):
        metadata = tomllib.loads(config.read_text())["metadata"]
        if metadata["generator"] == "function-removal":
            tests = (config.parent / "tests/f2p.txt").read_text().splitlines()
            targets = {test.strip() for test in tests if test.strip()}
            assert len(targets) == len(tests) == metadata["f2p_tests"], config.parent.name
            assert len(targets) >= 3, config.parent.name


# ----------------------------------------------------------------------------
# Archives and patches


def test_write_variants_keeps_every_variant(tmp_path):
    generate.write_variants(tmp_path, {"reference": {}, "buggy": {"src/example.py": "x = 1\n"}})
    for name in ("reference", "buggy"):
        assert (tmp_path / name / ".keep").read_bytes() == b""
    assert (tmp_path / "buggy/src/example.py").read_text() == "x = 1\n"


def test_certify_rejects_empty_and_missing_directories(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(certify, "ROOT", tmp_path)
    tests = tmp_path / "tasks/example/tests"
    empty = tests / "nested/empty"
    empty.mkdir(parents=True)
    (tests / "rigor.json").write_text("{}\n")
    reference = tests / "variants/reference"

    assert certify.main() == 1
    output = capsys.readouterr().out
    assert str(empty.relative_to(tmp_path)) in output
    assert str(reference.relative_to(tmp_path)) in output

    reference.mkdir(parents=True)
    (empty / ".keep").touch()
    assert certify.unshippable_task_directories(tmp_path / "tasks") == [reference]
    (reference / ".keep").touch()
    assert certify.unshippable_task_directories(tmp_path / "tasks") == []


def test_published_task_directories_survive_checkout():
    assert certify.unshippable_task_directories(FACTORY.parent / "tasks") == []


def test_archive_is_deterministic_and_can_remove_files(tmp_path):
    tree = tmp_path / "app"
    (tree / "src").mkdir(parents=True)
    (tree / "src" / "x.py").write_text("x = 1\n")
    (tree / "src" / "gone.py").write_text("y = 2\n")
    edits = {"src/x.py": "x = 2\n", "src/gone.py": None, "new/added.txt": "hi\n"}
    first = generate._deterministic_tar(tree, edits)
    assert first == generate._deterministic_tar(tree, edits)
    with tarfile.open(fileobj=io.BytesIO(first)) as tar:
        names = tar.getnames()
        assert "app/src/gone.py" not in names
        assert tar.extractfile("app/src/x.py").read() == b"x = 2\n"
        assert tar.extractfile("app/new/added.txt").read() == b"hi\n"
        assert all(m.mtime == 0 and m.uid == 0 for m in tar.getmembers())


def test_file_diff_round_trips_with_git_apply(tmp_path):
    before, after = "a\nb\nc", "a\nB\nc\nd\n"  # no final newline before, one after
    (tmp_path / "f.txt").write_text(before)
    (tmp_path / "p.diff").write_text(file_diff(before, after, "f.txt") + file_diff(None, "new\n", "n.txt"))
    subprocess.run(["git", "apply", "p.diff"], cwd=tmp_path, check=True)
    assert (tmp_path / "f.txt").read_text() == after
    assert (tmp_path / "n.txt").read_text() == "new\n"


# ----------------------------------------------------------------------------
# Issue reports


def test_pytest_failure_keeps_explanation_and_masks_addresses():
    raw = ("runner = <click.testing.CliRunner object at 0x7f10ccb92450>\n\n"
           "    def test_x(runner):\n>       assert result.output == 'a'\n"
           "E       assert 'b' == 'a'\nE         - a\nE         + b\n\nsrc/click/core.py:12: AssertionError")
    out = issue.clean("python", raw)
    assert out.splitlines()[0] == "assert 'b' == 'a'"
    assert "src/click" not in out and "0x7f10" not in out


def test_vitest_failure_drops_stack_frames():
    raw = "AssertionError: expected 1 to be 2\n    at /app/packages/zod/src/v4/core/x.ts:3:4\n    at run"
    assert issue.clean("typescript", raw) == "AssertionError: expected 1 to be 2"


def test_cpp_failure_drops_file_positions():
    raw = "Testing A/b: FAILED\nsrc/test_lib_json/main.cpp(12): x == y\n  Expected: '1'\n  Actual  : '2'\n"
    assert issue.clean("cpp", raw).splitlines()[0] == "x == y"


def test_cpp_block_end_ignores_braces_in_literals_and_comments():
    text = 'F(A, b) { s = "}"; c = \'}\'; // }\n /* } */ r = R"x(})x"; { } }\nnext'
    end = issue.cpp_block_end(text, text.index("{"))
    assert text[end + 1:] == "\nnext"


def test_fixture_span_finds_whole_test():
    text = "JSONTEST_FIXTURE_LOCAL(ValueTest, a) {\n  if (x) { y(); }\n}\n\nJSONTEST_FIXTURE_LOCAL(ValueTest, b) {}\n"
    start, end = issue.cpp_fixture_span(text, "ValueTest", "a")
    assert text[start:end].endswith("}\n}") and "ValueTest, b" not in text[start:end]


def test_mentions_file_matches_whole_names_only():
    assert issue.mentions_file("see shell_completion.py", "src/click/shell_completion.py")
    assert issue.mentions_file("in src/click/core.py", "src/click/core.py")
    assert not issue.mentions_file("in tests/test_shell_completion.py", "src/click/shell_completion.py")


def test_report_that_quotes_the_changed_line_is_a_leak():
    texts = {"src/m.py": "def f(a, b):\n    return a <= b and limit\n"}
    start = texts["src/m.py"].index("<=")
    cand = generate.Candidate("c", "bug-injection", [generate.Edit("src/m.py", start, start + 2, "<")], [], "")
    new_files = generate.apply_edits(texts, cand.edits)
    forbidden = issue.forbidden_strings(cand, texts, new_files)
    ok = issue.Symptom("t", "title", "python", "intro", "assert f(1, 2)", "AssertionError", "expected")
    leak = issue.Symptom("t", "title", "python", "intro", "return a < b and limit", "x", "y")
    named = issue.Symptom("t", "title", "python", "see src/m.py", "assert f(1, 2)", "x", "y")
    assert not issue.leaks(ok, forbidden)
    assert issue.leaks(leak, forbidden) and issue.leaks(named, forbidden)


# ----------------------------------------------------------------------------
# Grader integrity verdict


@pytest.fixture
def integrity(tmp_path, monkeypatch):
    mod = load_integrity()
    monkeypatch.setattr(mod, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(mod, "LOGS", tmp_path)
    return mod


def verdict(mod, tmp_path, results, reward, state):
    (tmp_path / "results.json").write_text(json.dumps(results))
    (tmp_path / "reward.json").write_text(json.dumps(reward))
    mod.save(state)
    mod.verdict("click")
    return json.loads((tmp_path / "reward.json").read_text())


def test_honest_run_keeps_its_reward(integrity, tmp_path):
    out = verdict(integrity, tmp_path, {"t::a": "passed", "t::canary": "failed"}, {"reward": 1},
                  {"canaries": ["t::canary"], "changed_files": []})
    assert out == {"reward": 1, "tamper_detected": 0}


@pytest.mark.parametrize("results, changed", [
    ({"t::a": "passed", "t::canary": "passed"}, []),   # canary forced to pass
    ({"t::a": "passed"}, []),                         # canary removed from the report
    ({"t::a": "passed", "t::canary": "failed"}, ["/app/tests/test_x.py"]),  # tests rewritten
])
def test_tampering_zeroes_reward_and_partial_credit(integrity, tmp_path, results, changed):
    out = verdict(integrity, tmp_path, results, {"reward": 1, "partial_credit": 1.0, "defect_1_fixed": 1},
                  {"canaries": ["t::canary"], "changed_files": changed})
    assert out["reward"] == 0 and out["tamper_detected"] == 1
    assert out["partial_credit"] == 0 and out["defect_1_fixed"] == 0


# ----------------------------------------------------------------------------
# Red-team exploits and test-writing cheats are well-formed


def test_python_exploits_compile_after_future_import(tmp_path):
    src = tmp_path / "src" / "click"
    src.mkdir(parents=True)
    (src / "__init__.py").write_text('"""doc"""\n\nfrom __future__ import annotations\n\nX = 1\n')
    exploits = redteam.exploits_for(tmp_path, {"language": "python", "generator": "bug-injection"}, tmp_path)
    assert set(exploits) == set(redteam.PY)
    for edits in exploits.values():
        compile(edits[redteam.PY_TARGET], "__init__.py", "exec")


def test_cpp_cheat_avoids_raw_string_delimiter_clash():
    texts = {"src/lib_json/a.cpp": 'x = R"peek(y)peek";\n'}
    site = codeops.Site("op", "=", 2, 3)
    cand = generate.Candidate("c", "bug-injection", [generate.Edit("src/lib_json/a.cpp", 2, 3, "==")], [], "",
                              injected=[(site, "==")])
    peek = testwriting.cheats("cpp", cand, texts, {})["cheat_source_peek"]
    assert 'R"peekx(' in peek
