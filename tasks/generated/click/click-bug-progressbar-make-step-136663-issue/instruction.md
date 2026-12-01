# Regression: progressbar update with item show func

After updating to the latest version of click from this repository, something that used to work no longer does.

## Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_termui.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_progressbar_update_with_item_show_func(runner, monkeypatch):
    @click.command()
    def cli():
        with click.progressbar(
            length=6, item_show_func=lambda x: f"Custom {x}"
        ) as progress:
            while not progress.finished:
                progress.update(2, progress.pos)
                click.echo()

    monkeypatch.setattr(click._termui_impl, "isatty", lambda _: True)
    output = runner.invoke(cli, []).output

    lines = [line for line in output.split("\n") if "[" in line]

    assert "Custom 0" in lines[0]
    assert "Custom 2" in lines[1]
    assert "Custom 4" in lines[2]
```

## What happens

```
AssertionError: assert 'Custom 2' in '\x1b[?25h'
```

## What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). Please find the cause in the library source and fix it. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
