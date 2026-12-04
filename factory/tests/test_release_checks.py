"""Exit codes and diagnostics used by the release pipeline."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

FACTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FACTORY))

import certify  # noqa: E402
import generate  # noqa: E402


@pytest.mark.parametrize("inside", [True, False])
def test_report_location_for_relative_output(tmp_path, monkeypatch, capsys, inside):
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(generate, "ROOT", project)
    monkeypatch.chdir(project)
    path = Path("report.json") if inside else Path("../report.json")
    report = {"accepted": 1, "count_requested": 1, "candidates_tried": 2, "elapsed_sec": 1, "funnel": {}}
    assert generate.finish_report(path, report) == 0
    assert json.loads(path.read_text()) == report
    assert capsys.readouterr().out.rstrip().endswith(f"report {path if inside else path.resolve()}")


@pytest.mark.parametrize("first,second,message", [
    ((2, 0), (2, 0), None),
    ((2, 7), (2, 0), "run 1 exited with code 7"),
    ((2, 0), (2, 7), "run 2 exited with code 7"),
    ((1, 0), (1, 0), "run 1 expected 2 task folders, found 1"),
    ((2, 0), (1, 0), "run 2 expected 2 task folders, found 1"),
    ((2, 0), (3, 0), "run 2 expected 2 task folders, found 3"),
])
def test_repro_cli_checks_both_runs(tmp_path, first, second, message):
    factory = tmp_path / "factory"
    factory.mkdir()
    shutil.copy(FACTORY / "repro_check.py", factory)
    (factory / "runs.json").write_text(json.dumps({"run1": first, "run2": second}))
    (factory / "generate.py").write_text(
        "import json, sys\n"
        "from pathlib import Path\n"
        "out = Path(sys.argv[sys.argv.index('--out') + 1])\n"
        "count, code = json.loads(Path(__file__).with_name('runs.json').read_text())[out.name]\n"
        "for i in range(count):\n"
        "    task = out / 'click' / f'task-{i}'\n"
        "    task.mkdir(parents=True)\n"
        "    (task / 'task.toml').touch()\n"
        "extra = out / 'click' / 'diagnostics'\n"
        "extra.mkdir(parents=True)\n"
        "(extra / 'log.txt').touch()\n"
        "sys.exit(code)\n"
    )
    validation = tmp_path / "validation"
    validation.mkdir()
    key = "click:bug-injection:seed1"
    evidence = validation / "repro-checks.json"
    evidence.write_text(json.dumps({key: {"identical": True}}))
    proc = subprocess.run([sys.executable, str(factory / "repro_check.py"), "--repo", "click",
                           "--strategy", "bug-injection", "--count", "2"], capture_output=True, text=True)
    assert proc.returncode == (1 if message else 0)
    assert json.loads(evidence.read_text())[key]["identical"] is (message is None)
    if message:
        assert message in proc.stderr


@pytest.mark.parametrize("verdict,expected", [("pass", 0), ("fail", 1), ("unknown", 1)])
def test_certify_returns_status_after_writing_report(tmp_path, monkeypatch, capsys, verdict, expected):
    (tmp_path / "validation").mkdir()
    checks = dict.fromkeys(certify.LABELS, "pass")
    checks.update(regression_guard=verdict, partial_fixes_rejected="n/a")
    row = {"task": "example", "set": "hand-made", "kind": "feature-removal", "kill_rate": 1.0,
           "meets_95_floor": True, "checks": checks}
    monkeypatch.setattr(certify, "ROOT", tmp_path)
    monkeypatch.setattr(certify, "collect", lambda: [row])
    monkeypatch.setattr(certify, "evaluate", lambda task, patches, rt: task)
    monkeypatch.setattr(certify, "write_matrix", lambda raw, patches, rt: None)
    assert certify.main() == expected
    assert json.loads((tmp_path / "validation/rigor.json").read_text()) == [row]
    assert "example" in (tmp_path / "RIGOR.md").read_text()
    output = capsys.readouterr().out
    if expected:
        assert "[FAIL]" in output and f"example: regression_guard={verdict}" in output
    else:
        assert "[OK]" in output
