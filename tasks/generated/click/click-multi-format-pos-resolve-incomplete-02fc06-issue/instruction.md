# 2 regressions after the latest changes

Several things broke in click with the latest changes. I found 2 problems that look independent of each other.

## Problem 1: progressbar format pos

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_termui.py` and uses the fixtures in `tests/conftest.py`):

```python
@pytest.mark.parametrize("pos, length", [(0, 5), (-1, 1), (5, 5), (6, 5), (4, 0)])
def test_progressbar_format_pos(runner, pos, length):
    with _create_progress(length, pos=pos) as progress:
        result = progress.format_pos()
        assert result == f"{pos}/{length}"
```

### What happens

```
AssertionError: assert '-1' == '-1/1'

  - -1/1
  + -1
```

### What I expected

The assertions in the test should hold, as they did before.

The failing case is `pos = -1`, `length = 1`.

## Problem 2: group

### Steps to reproduce

Here is a small pytest test that shows the problem (it belongs in `tests/test_shell_completion.py`):

```python
def test_group():
    cli = Group("cli", params=[Option(["-a"])], commands=[Command("x"), Command("y")])
    assert _get_words(cli, [], "") == ["x", "y"]
    assert _get_words(cli, [], "-") == ["-a", "--help"]
```

### What happens

```
AssertionError: assert ['x', 'y'] == ['-a', '--help']

  At index 0 diff: 'x' != '-a'
  Use -v to get more diff
```

### What I expected

The assertions in the test should hold, as they did before.

---

The repository in `/app` is the click library (source under `/app/src/click`). These are independent defects in different parts of the library. Please find and fix every one of them; fixing only some is not enough. The project's tests that cover this behaviour are not included in your copy of the repository. Grading runs the project's full original test suite, including those tests, and every test that passes now must still pass. Do not modify the tests.

Run the test suite from `/app` with `python -m pytest tests`.
