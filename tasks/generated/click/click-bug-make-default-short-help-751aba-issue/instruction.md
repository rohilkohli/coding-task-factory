# Regression: summary line

I think a recent change broke click: the example below used to work and now fails.

## Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_basic.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_summary_line(runner):
    @click.group()
    def cli():
        pass

    @cli.command()
    def cmd():
        """
        Summary line without period

        Here is a sentence. And here too.
        """
        pass

    result = runner.invoke(cli, ["--help"])
    assert "Summary line without period" in result.output
    assert "Here is a sentence." not in result.output
```

## What happens

```
AssertionError: assert 'Summary line without period' in 'Usage: cli [OPTIONS] COMMAND [ARGS]...\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  cmd  line without period\n'
 +  where 'Usage: cli [OPTIONS] COMMAND [ARGS]...\n\nOptions:\n  --help  Show this message and exit.\n\nCommands:\n  cmd  line without period\n' = <Result okay>.output
```

## What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
