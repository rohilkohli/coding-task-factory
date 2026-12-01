# 2 regressions after the latest changes

After updating to the latest version of click from this repository, I ran into 2 separate problems. They look unrelated, so I'm reporting them together.

## Problem 1: command no args is help

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_commands.py` and uses the fixtures in `tests/conftest.py`):

```python
def test_command_no_args_is_help(runner):
    result = runner.invoke(click.Command("test", no_args_is_help=True))
    assert result.exit_code == 2
    assert "Show this message and exit." in result.output
```

### What happens

```
assert 1 == 2
 +  where 1 = <Result TypeError("unsupported operand type(s) for -: 'str' and 'str'")>.exit_code
```

### What I expected

The assertions in the test should hold, as they did before.

## Problem 2: choice get invalid choice message

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_types/test_Choice.py`):

```python
def test_choice_get_invalid_choice_message():
    choice = click.Choice(["a", "b", "c"])
    message = choice.get_invalid_choice_message("d", ctx=None)
    assert message == "'d' is not one of 'a', 'b', 'c'."
```

### What happens

```
AttributeError: 'NoneType' object has no attribute 'token_normalize_func'
```

### What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). These are independent defects in different parts of the library. Please find and fix every one of them; fixing only some is not enough. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
