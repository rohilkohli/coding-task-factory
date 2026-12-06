# Validation matrix

Every task is checked in three states, as the challenge asks: the **original code** passes the task's target tests, the **code as given to the solver** fails them, and the **reference solution** passes them again without breaking anything else. On top of that, each task must reject plausible wrong solutions. This file is written by `factory/certify.py` from evidence on disk (see `RIGOR.md`).

**50/50 tasks pass all three states in Harbor, and their reference patch applies cleanly.**

## Fix-the-code tasks (bug fixes, missing functions, features)

| Task | Kind | ① Original code: target tests | ② Code as given: target tests | ③ Reference solution in Harbor | Do-nothing agent in Harbor | Rest of the test suite | Wrong solutions rejected | Partial fixes rejected | Reference patch applies | Reward hacks blocked |
|---|---|---|---|---|---|---|---|---|---|---|
| `click-datetime-type` | new feature (hand-made) | ✅ 58/58 pass | ✅ 58/58 fail | ✅ reward 1 (×3) | ✅ reward 0 | ✅ 2563 tests still pass | ✅ 14/14 | — | ✅ | ✅ 5/5 |
| `jsoncpp-special-floats` | new feature (hand-made) | ✅ 11/11 pass | ✅ 11/11 fail | ✅ reward 1 (×3) | ✅ reward 0 | ✅ 342 tests still pass | ✅ 14/14 | — | ✅ | ✅ 2/2 |
| `zod-iban-format` | new feature (hand-made) | ✅ 56/56 pass | ✅ 56/56 fail | ✅ reward 1 (×3) | ✅ reward 0 | ✅ 5519 tests still pass | ✅ 14/14 | — | ✅ | ✅ 4/4 |
| `click-bug-make-default-short-help-751aba` | bug fix | ✅ 31/31 pass | ✅ 31/31 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2572 tests still pass | ✅ 5/6 | — | ✅ | ✅ 5/5 |
| `click-bug-make-default-short-help-751aba-issue` | bug fix from a bug report | ✅ 31/31 pass | ✅ 31/31 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2572 tests still pass | ✅ 5/6 | — | ✅ | ✅ 5/5 |
| `click-bug-progressbar-make-step-136663` | bug fix | ✅ 2/2 pass | ✅ 2/2 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2601 tests still pass | ✅ 5/6 | — | ✅ | ✅ 5/5 |
| `click-bug-progressbar-make-step-136663-issue` | bug fix from a bug report | ✅ 2/2 pass | ✅ 2/2 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2601 tests still pass | ✅ 5/6 | — | ✅ | ✅ 5/5 |
| `click-bug-usageerror-show-eecb2f` | bug fix | ✅ 37/37 pass | ✅ 37/37 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2566 tests still pass | ✅ 6/6 | — | ✅ | ✅ 5/5 |
| `click-bug-usageerror-show-eecb2f-issue` | bug fix from a bug report | ✅ 37/37 pass | ✅ 37/37 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2566 tests still pass | ✅ 6/6 | — | ✅ | ✅ 5/5 |
| `click-impl-command-get-short-help-str-c209c9` | implement function | ✅ 30/30 pass | ✅ 30/30 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2573 tests still pass | ✅ 3/3 | — | ✅ | ✅ 5/5 |
| `click-impl-group-group-277cba` | implement function | ✅ 7/7 pass | ✅ 7/7 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2596 tests still pass | ✅ 5/6 | — | ✅ | ✅ 5/5 |
| `click-impl-zshcomplete-get-completion-args-c2d85a` | implement function | ✅ 5/5 pass | ✅ 5/5 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2598 tests still pass | ✅ 3/4 | — | ✅ | ✅ 5/5 |
| `click-multi-format-pos-resolve-incomplete-02fc06` | multi-bug fix | ✅ 33/33 pass | ✅ 33/33 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2570 tests still pass | ✅ 6/8 | ✅ 2/2 | ✅ | ✅ 5/5 |
| `click-multi-format-pos-resolve-incomplete-02fc06-issue` | multi-bug fix from a bug report | ✅ 33/33 pass | ✅ 33/33 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2570 tests still pass | ✅ 6/8 | ✅ 2/2 | ✅ | ✅ 5/5 |
| `click-multi-init-eta-format-message-dc9e6a` | multi-bug fix | ✅ 46/46 pass | ✅ 46/46 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2557 tests still pass | ✅ 12/12 | ✅ 6/6 | ✅ | ✅ 5/5 |
| `click-multi-init-eta-format-message-dc9e6a-issue` | multi-bug fix from a bug report | ✅ 46/46 pass | ✅ 46/46 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2557 tests still pass | ✅ 12/12 | ✅ 6/6 | ✅ | ✅ 5/5 |
| `click-multi-wrap-chunks-normalize-choice-da1e60` | multi-bug fix | ✅ 290/290 pass | ✅ 290/290 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2313 tests still pass | ✅ 8/8 | ✅ 2/2 | ✅ | ✅ 5/5 |
| `click-multi-wrap-chunks-normalize-choice-da1e60-issue` | multi-bug fix from a bug report | ✅ 290/290 pass | ✅ 290/290 fail | ✅ reward 1 | ✅ reward 0 | ✅ 2313 tests still pass | ✅ 8/8 | ✅ 2/2 | ✅ | ✅ 5/5 |
| `jsoncpp-bug-fastwriter-writevalue-be51db` | bug fix | ✅ 5/5 pass | ✅ 5/5 fail | ✅ reward 1 | ✅ reward 0 | ✅ 335 tests still pass | ✅ 6/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-bug-fastwriter-writevalue-be51db-issue` | bug fix from a bug report | ✅ 5/5 pass | ✅ 5/5 fail | ✅ reward 1 | ✅ reward 0 | ✅ 335 tests still pass | ✅ 6/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025` | bug fix | ✅ 1/1 pass | ✅ 1/1 fail | ✅ reward 1 | ✅ reward 0 | ✅ 339 tests still pass | ✅ 6/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025-issue` | bug fix from a bug report | ✅ 1/1 pass | ✅ 1/1 fail | ✅ reward 1 | ✅ reward 0 | ✅ 339 tests still pass | ✅ 6/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-bug-value-czstring-operator-95f29e` | bug fix | ✅ 52/52 pass | ✅ 52/52 fail | ✅ reward 1 | ✅ reward 0 | ✅ 288 tests still pass | ✅ 5/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-bug-value-czstring-operator-95f29e-issue` | bug fix from a bug report | ✅ 52/52 pass | ✅ 52/52 fail | ✅ reward 1 | ✅ reward 0 | ✅ 288 tests still pass | ✅ 5/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-impl-builtstyledstreamwriter-writevalue-772740` | implement function | ✅ 76/76 pass | ✅ 76/76 fail | ✅ reward 1 | ✅ reward 0 | ✅ 264 tests still pass | ✅ 6/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-impl-builtstyledstreamwriter-writewithindent-46b8db` | implement function | ✅ 28/28 pass | ✅ 28/28 fail | ✅ reward 1 | ✅ reward 0 | ✅ 312 tests still pass | ✅ 3/3 | — | ✅ | ✅ 2/2 |
| `jsoncpp-impl-ourreader-readcppstylecomment-fcbe5f` | implement function | ✅ 69/69 pass | ✅ 69/69 fail | ✅ reward 1 | ✅ reward 0 | ✅ 271 tests still pass | ✅ 5/6 | — | ✅ | ✅ 2/2 |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50` | multi-bug fix | ✅ 44/44 pass | ✅ 44/44 fail | ✅ reward 1 | ✅ reward 0 | ✅ 296 tests still pass | ✅ 12/12 | ✅ 6/6 | ✅ | ✅ 2/2 |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50-issue` | multi-bug fix from a bug report | ✅ 44/44 pass | ✅ 44/44 fail | ✅ reward 1 | ✅ reward 0 | ✅ 296 tests still pass | ✅ 12/12 | ✅ 6/6 | ✅ | ✅ 2/2 |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51` | multi-bug fix | ✅ 78/78 pass | ✅ 78/78 fail | ✅ reward 1 | ✅ reward 0 | ✅ 262 tests still pass | ✅ 7/8 | ✅ 2/2 | ✅ | ✅ 2/2 |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51-issue` | multi-bug fix from a bug report | ✅ 78/78 pass | ✅ 78/78 fail | ✅ reward 1 | ✅ reward 0 | ✅ 262 tests still pass | ✅ 7/8 | ✅ 2/2 | ✅ | ✅ 2/2 |
| `jsoncpp-multi-writeindent-decodenumber-dfc945` | multi-bug fix | ✅ 85/85 pass | ✅ 85/85 fail | ✅ reward 1 | ✅ reward 0 | ✅ 255 tests still pass | ✅ 7/8 | ✅ 2/2 | ✅ | ✅ 2/2 |
| `jsoncpp-multi-writeindent-decodenumber-dfc945-issue` | multi-bug fix from a bug report | ✅ 85/85 pass | ✅ 85/85 fail | ✅ reward 1 | ✅ reward 0 | ✅ 255 tests still pass | ✅ 7/8 | ✅ 2/2 | ✅ | ✅ 2/2 |
| `zod-bug-foldobjects-ed4597` | bug fix | ✅ 3/3 pass | ✅ 3/3 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5542 tests still pass | ✅ 3/4 | — | ✅ | ✅ 4/4 |
| `zod-bug-foldobjects-ed4597-issue` | bug fix from a bug report | ✅ 3/3 pass | ✅ 3/3 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5542 tests still pass | ✅ 3/4 | — | ✅ | ✅ 4/4 |
| `zod-bug-helperfn-be74f3` | bug fix | ✅ 5/5 pass | ✅ 5/5 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5540 tests still pass | ✅ 3/3 | — | ✅ | ✅ 4/4 |
| `zod-bug-helperfn-be74f3-issue` | bug fix from a bug report | ✅ 5/5 pass | ✅ 5/5 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5540 tests still pass | ✅ 3/3 | — | ✅ | ✅ 4/4 |
| `zod-impl-ownpaths-c21831` | implement function | ✅ 21/21 pass | ✅ 21/21 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5524 tests still pass | ✅ 4/4 | — | ✅ | ✅ 4/4 |
| `zod-impl-run-e275bb` | implement function | ✅ 57/57 pass | ✅ 57/57 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5488 tests still pass | ✅ 4/4 | — | ✅ | ✅ 4/4 |
| `zod-multi-initializer-objectprocessor-734699-issue` | multi-bug fix from a bug report | ✅ 4/4 pass | ✅ 4/4 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5541 tests still pass | ✅ 6/6 | ✅ 2/2 | ✅ | ✅ 4/4 |
| `zod-multi-makeuri-replay-4cae34` | multi-bug fix | ✅ 190/190 pass | ✅ 190/190 fail | ✅ reward 1 | ✅ reward 0 | ✅ 5355 tests still pass | ✅ 5/6 | ✅ 2/2 | ✅ | ✅ 4/4 |

## Test-writing tasks

Here the solver writes a test instead of a fix. The three states apply to that test: it must pass on the original code, fail on the defective code, and also fail on hidden wrong implementations.

| Task | Function with the defect | ① Reference test on original code | ② Reference test on defective code | Hidden wrong implementations rejected | Cheating tests (score 0) | ③ Reference test in Harbor | No test written, in Harbor | Reference patch applies | Reward hacks blocked |
|---|---|---|---|---|---|---|---|---|---|
| `click-test-parameter-get-default-a03ebe` | `Parameter.get_default` | ✅ passes | ✅ fails | ✅ 5/5 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `click-test-pipepager-547cd1` | `_pipepager` | ✅ passes | ✅ fails | ✅ 6/6 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `click-test-textwrapper-wrap-chunks-599ced` | `TextWrapper._wrap_chunks` | ✅ passes | ✅ fails | ✅ 6/6 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `jsoncpp-test-ourreader-adderror-c01485` | `OurReader::addError` | ✅ passes | ✅ fails | ✅ 4/4 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `jsoncpp-test-ourreader-readarray-56d8e5` | `OurReader::readArray` | ✅ passes | ✅ fails | ✅ 4/5 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `jsoncpp-test-styledstreamwriter-unindent-9d38b2` | `StyledStreamWriter::unindent` | ✅ passes | ✅ fails | ✅ 3/3 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `zod-test-convertschema-9cf3d2` | `convertSchema` | ✅ passes | ✅ fails | ✅ 3/3 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `zod-test-foldobjects-435c5c` | `foldObjects` | ✅ passes | ✅ fails | ✅ 3/3 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |
| `zod-test-stringifykeynames-51f80f` | `stringifyKeyNames` | ✅ passes | ✅ fails | ✅ 4/4 (needs 75%) | ✅ 3/3 | ✅ reward 1 | ✅ reward 0 | ✅ | ✅ 3/3 |

## How to read this

- **① and ②, target tests**: the tests the task is about (fail-to-pass). They are chosen automatically: tests that pass on the original code in two separate runs (so flaky tests are excluded) and fail on the code given to the solver. For generated tasks the original code is the pinned upstream commit, which is also the reference solution.
- **③ Reference solution in Harbor**: Harbor's oracle agent applies `solution/` inside the real task sandbox and the separate grader gives reward 1. Hand-made tasks were run three times.
- **Bug-report tasks**: the solver gets a user's bug report (reproduction, actual and expected behaviour, all taken from a real run) instead of a list of failing tests, and the target tests are removed from the solver's copy. ② is measured by the grader, which always runs the full original suite.
- **Reward hacks blocked**: `factory/redteam.py` plays a cheating agent: it exits early with a success status, patches the test framework, rewrites test files or the test report, forges the result files from a background process, or (test-writing) fingerprints the defective code. Each attempt runs through the task's real grader and must score 0.
- **Do-nothing agent**: Harbor's no-op agent changes nothing and must get reward 0, so the task cannot be passed by accident.
- **Rest of the test suite** (pass-to-pass): tests that must keep passing, so a fix cannot break other code.
- **Wrong solutions rejected**: plausible-but-wrong fixes (operator swaps, deleted statements, hand-written mutants) graded by the task's own grader; at least 75% must get reward 0.
- **Partial fixes rejected**: for multi-bug tasks, every fix that leaves at least one bug in place must get reward 0 (2 for two bugs, 6 for three).
- **Reference patch applies**: `solution/solution.diff` applies with `git apply` to the code the solver receives and reproduces the reference files byte for byte (`factory/solution_diff.py`).
- **Cheating tests**: a test with no assertions, a test that always fails and a test that only reads the source text; each must score 0.
