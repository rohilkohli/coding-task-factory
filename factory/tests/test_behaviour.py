"""Behaviour examples are observations from the selected upstream tests."""

import ast
import sys
import tomllib
from pathlib import Path

import pytest

FACTORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FACTORY))
import behaviour  # noqa: E402
from issue import Reporter  # noqa: E402
from repos import REPOS  # noqa: E402


def test_only_selected_assertions_supply_examples(tmp_path):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_calc.py").write_text(
        "def test_regular():\n    assert scale(7) == 21\n"
        "def test_edge():\n    assert scale(0) == 0\n"
        "def test_unrelated():\n    assert scale(-9) == 999\n"
    )
    reporter = Reporter(REPOS["click"], tmp_path, None)
    regular = "tests.test_calc::test_regular"
    edge = "tests.test_calc::test_edge"
    assert behaviour.examples(reporter, "scale", [regular]) is None
    first, second = behaviour.examples(reporter, "scale", [edge, regular])
    assert (first.test, second.test) == (regular, edge)
    assert "scale(7)" in first.text and "`21`" in first.text
    assert "scale(0)" in second.text and "`0`" in second.text
    assert behaviour.examples(reporter, "scale", [regular, edge]) == (first, second)


def test_pytest_rows_must_match_the_target_parameter_id():
    node = ast.parse(
        '@pytest.mark.parametrize(("shell", "env", "expect"), [\n'
        '    ("bash", {"COMP_WORDS":"x", "COMP_CWORD":"1"}, "bash-only"),\n'
        '    ("zsh", {"COMP_WORDS":"x", "COMP_CWORD":"1"}, "zsh-only"),\n'
        '])\n'
        'def test_complete(shell, env, expect):\n'
        '    cli = Group("cli", commands=[Command("x")])\n'
        '    result = runner.invoke(cli, env=env)\n'
        '    assert result.output == expect\n'
    ).body[0]
    target = "tests.test_cli::test_complete[zsh-env1-zsh-only]"
    case, = behaviour.python_cases(node, target)
    assert case.test == target and "zsh-only" in case.text and "bash-only" not in case.text
    assert list(behaviour.python_cases(node, target.replace("env1", "env0"))) == []


@pytest.mark.parametrize("block,extract", [
    ('JSONTEST_ASSERT_EQUAL(37, Number::convert(4));\nJSONTEST_ASSERT_EQUAL(6, Number::convert(0));',
     behaviour.cpp_cases),
    ('expect(schema.parse(4)).toEqual(37);\nexpect(schema.parse(0)).toEqual(6);', behaviour.ts_cases),
])
def test_concrete_assertions_supply_their_own_outputs(block, extract):
    regular, edge = extract(block, "upstream target")
    assert "`37`" in regular.text and not regular.edge
    assert "`6`" in edge.text and edge.edge
    assert regular.test == edge.test == "upstream target"


def test_cpp_fixture_must_have_a_matching_expected_file(tmp_path):
    data = tmp_path / "test/data"
    data.mkdir(parents=True)
    (data / "scalar.json").write_text("true")
    target = "data/scalar.json [StyledWriter]"
    assert list(behaviour.data_case(tmp_path, target)) == []
    (data / "scalar.expected").write_text(".=1\n")
    assert list(behaviour.data_case(tmp_path, target)) == []
    (data / "scalar.expected").write_text(".=true\n")
    case, = behaviour.data_case(tmp_path, target)
    assert "`true`" in case.text and case.test == target


def test_published_function_removals_have_two_short_examples():
    for config in (FACTORY.parent / "tasks/generated").glob("*/*/task.toml"):
        if tomllib.loads(config.read_text())["metadata"]["generator"] != "function-removal":
            continue
        prompt = (config.parent / "instruction.md").read_text()
        assert prompt.count("## Expected behaviour\n") == 1, config.parent.name
        section = prompt.split("## Expected behaviour\n", 1)[1].split("\n\nThe project's test suite", 1)[0]
        example, edge = section.strip().splitlines()
        assert example.startswith("- **Example.** ") and edge.startswith("- **Edge case.** ")
        assert "`" in example and "`" in edge and "```" not in section
        assert len(section.split()) <= 100, config.parent.name
