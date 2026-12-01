# Regression: formatting usage error no help

Since pulling the latest changes, click behaves differently from before in the case below.

## Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_formatting.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_formatting_usage_error_no_help(runner):
    @click.command(add_help_option=False)
    @click.argument("arg")
    def cmd(arg):
        click.echo(f"arg:{arg}")

    result = runner.invoke(cmd, [])
    assert result.exit_code == 2
    assert result.output.splitlines() == [
        "Usage: cmd [OPTIONS] ARG",
        "",
        "Error: Missing argument 'ARG'.",
    ]
```

## What happens

```
assert ["Error: Miss...ument 'ARG'."] == ['Usage: cmd ...ument 'ARG'."]

  At index 0 diff: "Error: Missing argument 'ARG'." != 'Usage: cmd [OPTIONS] ARG'
  Right contains 2 more items, first extra item: ''
  Use -v to get more diff
```

## What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
