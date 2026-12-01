# 3 regressions after the latest changes

Several things broke in click with the latest changes. I found 3 problems that look independent of each other.

## Problem 1: deprecated empty help no leading space

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_commands.py` and uses the fixtures in `tests/conftest.py`):

```python
@pytest.mark.parametrize("deprecated", [True, "USE OTHER COMMAND INSTEAD"])
@pytest.mark.parametrize("doc", ["", None])
def test_deprecated_empty_help_no_leading_space(runner, doc, deprecated):
    """A command with empty or missing help text must render the deprecation
    label at the normal indentation, without a stray leading space.
    """

    @click.command(deprecated=deprecated, help=doc)
    def cli():
        pass

    out = runner.invoke(cli, ["--help"]).output
    assert "\n  (DEPRECATED" in out
    assert "\n   (DEPRECATED" not in out
```

### What happens

```
AssertionError: assert '\n  (DEPRECATED' in 'Usage: cli [OPTIONS]\n\n   (DEPRECATED)\n\n Options:\n   --help  Show this message and exit.\n'
```

### What I expected

The assertions in the test should hold, as they did before.

The failing case is `deprecated = True`, `doc = ''`.

## Problem 2: progressbar update

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_termui.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_progressbar_update(runner, monkeypatch):
    fake_clock = FakeClock()

    @click.command()
    def cli():
        with click.progressbar(range(4)) as progress:
            for _ in progress:
                fake_clock.advance_time()
                print("")

    monkeypatch.setattr(time, "time", fake_clock.time)
    monkeypatch.setattr(click._termui_impl, "isatty", lambda _: True)
    output = runner.invoke(cli, []).output

    lines = [line for line in output.split("\n") if "[" in line]

    assert "  0%" in lines[0]
    assert " 25%  00:00:03" in lines[1]
    assert " 50%  00:00:02" in lines[2]
    assert " 75%  00:00:01" in lines[3]
    assert "100%          " in lines[4]
```

### What happens

```
AssertionError: assert ' 25%  00:00:03' in '\r  [#########---------------------------]   25%  00:00:05'
```

### What I expected

The assertions in the test should hold, as they did before.

## Problem 3: missing required flag

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_options.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_missing_required_flag(runner):
    cli = click.Command(
        "cli", params=[click.Option(["--on/--off"], is_flag=True, required=True)]
    )
    result = runner.invoke(cli)
    assert result.exit_code == 2
    assert "Error: Missing option '--on'." in result.output
```

### What happens

```
assert "Error: Missing option '--on'." in "Usage: cli [OPTIONS]\nTry 'cli --help' for help.\n\nError: Missing None '--on'.\n"
 +  where "Usage: cli [OPTIONS]\nTry 'cli --help' for help.\n\nError: Missing None '--on'.\n" = <Result SystemExit(2)>.output
```

### What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). These are independent defects in different parts of the library. Please find and fix every one of them; fixing only some is not enough. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
