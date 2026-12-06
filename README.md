# Coding Task Factory

Creates, validates and packages realistic coding tasks from real codebases
(pallets/click, colinhacks/zod, open-source-parsers/jsoncpp) in the
[Harbor](https://www.harborframework.com/) task format, for evaluating AI
coding agents. Built for the Innodata AI Hackathon 2026, Challenge 01.

## At a glance

- **One reusable factory, three languages.** The same pipeline turns
  click (Python), zod (TypeScript) and jsoncpp (C++) into tasks; a
  repository is one entry in `factory/repos.py` plus a grader template.
- **50 tasks** (3 hand-made features, 47 generated) of **5 kinds**: bug fix,
  implement a function, multi-bug fix, write a rigorous test, and fix a bug
  from a **user's bug report** written from real failure output.
- **Validated three ways for every task:** the original code passes the
  target tests, the code given to the solver fails them, and the reference
  solution passes again in Harbor (oracle 1, no-op 0), while plausible wrong
  solutions are rejected (`validation/MATRIX.md`).
- **Grader integrity.** Before hardening, 11 of 25 red-team attempts fooled the graders. All **173 recorded attempts across 49 current tasks** scored 0. The replacement JsonCpp function-removal task is awaiting its own red-team result.
- **Repeatable:** the same seed regenerates every batch byte for byte, and
  each reference solution ships as a patch that applies cleanly.
- **Certified:** `RIGOR.md` checks every task for rigor, reliability and
  reproducibility from evidence on disk.

### Check it in five minutes

```bash
python3 -m pytest factory/tests -q            # the factory's own unit tests (seconds)
python3 factory/solution_diff.py              # every reference patch applies (50/50)
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a oracle -e docker
python3 factory/redteam.py tasks/generated/click/click-bug-usageerror-show-eecb2f
python3 factory/pipeline.py --repo click      # the whole factory for one repository
```

## Sample tasks

| Task | Language | What the agent must build |
|---|---|---|
| `click-datetime-type` | Python | click's `DateTime` parameter type |
| `zod-iban-format` | TypeScript | IBAN validation across zod core, classic, mini, JSON Schema and the AOT compiler |
| `jsoncpp-special-floats` | C++ | the `allowSpecialFloats` reader setting (`NaN`, `Infinity`, `-Infinity`, `+Infinity`) |

Each task is a feature-removal task. A real feature is removed from the
repository at a pinned commit, along with its tests and git history. The agent
gets a developer-style requirement, the upstream implementation is the
reference solution, and grading uses the upstream tests plus hidden tests.

## Validation (see `validation/SUMMARY.md`)

| Task | Feature tests | Regression tests | Flaky | Oracle ×3 | No-op | Wrong solutions rejected | Upstream tests alone |
|---|---|---|---|---|---|---|---|
| click-datetime-type | 58 | 2,563 | 0 | 1, 1, 1 | 0 | 14/14 | 9/14 |
| jsoncpp-special-floats | 11 | 342 | 0 | 1, 1, 1 | 0 | 14/14 | 11/14 |
| zod-iban-format | 56 | 5,519 | 0 | 1, 1, 1 | 0 | 14/14 | 9/14 |

Overall, the hidden tests reject 42/42 plausible-but-wrong solutions. The
upstream tests alone reject 29/42. On zod, the adversarial check surfaced two
real gaps (IBAN length bounds and abort semantics), and the hidden tests were
strengthened to close them.

## Automatic task generation

`factory/generate.py` produces new tasks from any of the three repositories
without human or LLM input:

| Strategy | What changes | What the agent must do |
|---|---|---|
| `bug-injection` | one realistic single-token defect inside a function (`<` → `<=`, `==` → `!=`, `&&` → `\|\|`, dropped `not`/`!`, `true` → `false`, off-by-one literal) | find and fix the regression; the failing tests are listed |
| `function-removal` | a function body replaced by a "not implemented" stub; signature and docs kept (for C++, the docs come from the public header) | re-implement the function |
| `multi-bug` | 2–3 individually validated defects in different functions, preferably different files | find and fix every defect; fixing only some still fails (partial credit reported per defect) |
| `test-writing` | a validated defect is injected and **the upstream tests that catch it are removed** | write a regression test that exposes the defect (pytest file, vitest file or C++ program); graded for *rigor* (below) |
| `bug-injection` / `multi-bug` with `--issue` | the same validated defects, but the instruction is **a user's bug report** and the failing tests are removed from the agent's copy | reproduce the bug from the report, find the cause and fix it (below) |

Functions and mutation sites are found with each language's own parser.
Python uses `ast`/`tokenize`, TypeScript uses the TypeScript compiler API, and
C++ uses a lexer that skips strings, comments and preprocessor lines plus brace
matching. Mutations therefore never land in strings or comments.

Every candidate passes the same gates as the hand-made tasks before it is kept:

1. **Screen.** The upstream suite runs in the task's verifier against the
   modified code. A candidate is rejected as *undetected* if no test notices
   the change, *too-broad* if more than 25% of the suite fails, *build-failure*
   if the code no longer builds, and *hangs* if it exceeds a timeout derived
   from the reference run time.
2. **Fail-to-pass / pass-to-pass.** F2P and P2P lists come from two reference
   runs, which also detect flaky tests, plus the candidate run. For an
   implement-a-function task, at least **3 distinct tests** must pass in both
   reference runs and fail on the stub. `--min-target-tests` sets this minimum.
   The generation report records `too-few-target-tests` when a candidate falls short.
   Its instruction gives a concrete input, the expected result and an edge
   case from those tests. If the factory cannot extract both examples, it
   records `no-behaviour-examples` and tries the next candidate.
3. **Adversarial strength.** Up to six plausible wrong fixes are graded on top
   of the reference: an operator mutation, a **statement deletion** (the
   pseudo-testedness operator from the mutation-testing literature, which
   works even on functions without operators), or another "fix" at the
   injected site. Deletions that would only cause a compile or name error,
   and deletions of assertions, are skipped, so the wrong fixes stay
   plausible. A task needs **at least 3 wrong fixes** (*too-few-wrong-fixes*
   otherwise). If more than 25% would score 1, it is rejected as
   *weak-tests*. For `multi-bug`, **every partial fix** (some defects left in)
   must also score 0 (*masked-bugs* otherwise).
4. **Package.** The candidate becomes a complete Harbor task with a
   deterministic tar archive, the reference solution, F2P/P2P lists, the
   instruction, a static difficulty score and full provenance in `task.toml`.

**Issue-report tasks read like real bug reports.** A plain bug-fix task lists
the failing tests. With `--issue`, the factory instead writes the kind of
report a user would file, built from real evidence and without an LLM:

1. It runs the repository's own grader once on the buggy code and keeps the
   failure output (pytest's JUnit XML, vitest's JSON report, jsoncpp's
   test-runner output).
2. For each defect it picks a failing test that makes a short reproduction:
   the test's code, or for jsoncpp data tests the JSON document itself.
3. It writes the report: *steps to reproduce*, *what happens* (the real
   failure message, with stack frames, library source lines, file paths and
   memory addresses removed) and *what I expected*. A multi-bug task gets
   one problem section per defect.
4. Every fail-to-pass test is removed from the agent's copy of the
   repository, as if the bug had slipped through untested. The agent cannot
   simply run the suite to find the failing tests; it has to reproduce the
   problem from the report. Grading is unchanged: the separate grader runs
   the full original suite.
5. A report is rejected if it quotes a changed source line or names a changed
   source file, because that would give the fix away
   (*issue-no-reproduction* if no failing test gives a clean reproduction,
   *issue-tests-not-removable* if a failing test cannot be removed cleanly).

The same seed gives the same defects as the plain run, so most bug-fix tasks
come in two versions: one with the failing tests listed and one with only a
bug report. These differ in the work itself (localising from symptoms
versus starting from known failing tests), not just in the wording. The
difficulty score adds 1 for the bug-report version.

**Test-writing tasks are graded for rigor, not just fail-to-pass.** The
agent's test file runs against the correct implementation (it must pass), the
defective one (it must fail) and the task's hidden plausible-but-wrong
implementations, which it must reject at a rate of at least 75%. Research on
bug-reproduction tests shows that a test can fail on the bug and pass on the
fix while still accepting wrong patches ("lax" tests); the rigor requirement
measures exactly that. A test-writing task is kept only if:

- the reference test, built from the removed upstream tests, earns reward 1;
  and
- three cheating tests earn 0: one without assertions, one that always fails,
  and one that only checks the source text around the defect.

It works the same way in all three languages; only the test format changes:

| Repository | The agent writes | The grader |
|---|---|---|
| click | `regression/test_regression.py` (pytest) | runs it from `tests/`, so the project's fixtures apply |
| zod | `regression/regression.test.ts` (vitest) | places it next to the upstream test file it replaces, so the same imports work; type checking off |
| jsoncpp | `regression/regression.cpp`, a program that exits 0 when the behaviour is correct | compiles it once with the jsontest harness, links it against the reference library objects (recompiling only the file a variant changes) and runs it |

The reference test is the upstream test file (click, zod) or the upstream unit
suite restricted to the affected test fixtures (jsoncpp). Tests that are not
stable in two reference runs are left out of it.

**Per-defect partial credit.** Multi-bug tasks keep a strict binary `reward`
and also report `defects_fixed`, `defects_total`, `partial_credit` and
`defect_<i>_fixed`. Each defect is judged by the tests it breaks on its own.
For example, on a 3-defect task, fixing only one defect gives
`partial_credit = 0.33`.

**Rigor certificate.** `factory/certify.py` writes `RIGOR.md`, which checks
every task for rigor (construction), reliability (evaluation) and
reproducibility (release) from evidence on disk. It also includes a
contamination disclosure. The command exits 1 if any check fails or has an
unknown result. With the hand-made Harbor trials in `jobs/` and the vendored
TypeScript compiler available, 49 of 50 tasks pass every applicable check.
The current release exits 1 for the missing red-team result for
`BuiltStyledStreamWriter::writeValue`.

**Validation matrix.** `validation/MATRIX.md` shows, for every task, the three
states the challenge asks for: the original code passes the target tests, the
code given to the solver fails them, and the reference solution passes them
again in Harbor (with the do-nothing agent scoring 0, the rest of the test
suite still passing and wrong solutions rejected). All 50 have the expected
Harbor oracle and no-op scores.

**Reference solution as a patch.** Every task's `solution/solution.diff` is the
reference solution as one patch against the code the solver receives.
`factory/solution_diff.py` applies each patch with `git apply` and checks that
the result is byte-identical to the reference files (50/50).

**Difficulty score.** This is a static, pre-run estimate. Published studies
find that task difficulty is predicted mainly by patch fragmentation and patch
size (see `docs/improvements-research.md`). Points are given for:

- **Locations:** 2 locations give +2; 3 or more give +3.
- **Files:** more than one file gives +1.
- **Code to write:** function bodies give +1 to +3; multi-line fixes give +1.
- **Failure signal:** 2 or fewer failing tests give +1 (harder to localise);
  30 or more give −1, but only for single-location changes.

A score of 0 or less is *easy*, 1–2 is *medium* and 3 or more is *hard*. Real
agent runs will calibrate it later.

Selection is seeded and spreads candidates across files. For a batch to pass
`factory/repro_check.py`, both generator runs must exit 0, produce the
requested number of task folders and match byte for byte. `factory/harbor_check.py`
runs Harbor's oracle and no-op agents over a generated set, and
`factory/report.py` writes the funnel and diversity report.

### Generated batch (seed 1), see `tasks/generated/REPORT.md`

- **47 tasks accepted from 308 candidates.** This count includes the
  single-bug pools that multi-bug and test-writing tasks are built from.
  The recorded runs rejected 65 undetected candidates, 57 with too few
  wrong fixes, 42 with weak tests, 13 that broke too much of the suite,
  8 that failed to build, 7 that timed out and 1 with too few target tests. Test-writing
  added 9 more: 4 reference tests were not rigorous enough, 1 was invalid,
  2 tasks could be passed by a cheating test and 2 had failing tests that
  could not be removed cleanly. Bug reports added 4 more: 2 had no clean
  reproduction and 2 had failing tests that could not be removed cleanly.
- **3 languages:** Python 18, C++ 18, TypeScript 11.
- **5 kinds:** 8 bug-injection, 8 function-removal, 7 multi-bug (two of
  them have 3 defects), 9 test-writing (3 per repository) and 15 bug-report
  tasks (8 single bug, 7 multi-bug). 14 of the 15 bug-report tasks share
  their defects with a plain task, so the same bug appears in both forms.
- **Coverage:** 19 source files and 40 distinct functions.
- **Difficulty (static score):** 9 easy, 23 medium and 15 hard. The first
  batch had no hard tasks.
- **Partial fixes:** every multi-bug task rejects every partial fix. That is
  2 partial fixes for 2-bug tasks and 6 for 3-bug tasks.
- **Harbor checks:** all tasks pass `harbor lint`, and Harbor's oracle (= 1)
  and no-op (= 0) runs.
- **Reproducibility:** the same seed gives byte-identical tasks.
  `repro_check.py` confirmed this for all 22 repo/strategy combinations in
  the batch, bug-report runs included (`validation/repro-checks.json`).

All eight published implement-a-function tasks have 5 to 76 distinct target
tests. The JsonCpp run rejected `Path::resolve` with 1. Its replacement,
`BuiltStyledStreamWriter::writeValue`, has 76 target tests and 264 regression
tests. In a fresh clone, Harbor gave the reference 1 and the no-op 0.
The generator rejected all 6 sampled wrong implementations. Both JsonCpp
repeat runs produced the same 48 files across 3 tasks.

The Click and Zod comparison runs reproduced all five published task folders
byte for byte. The release totals use the original generation reports for
those two batches.

**Effect of the round-2 improvements**, compared with the first batch:

- **Stricter bar, similar rejection rate.** With statement-deletion wrong
  fixes, each task needs **at least 3 wrong fixes** (before, 1 was enough),
  yet the rate of rejections for lack of wrong fixes stayed about the same:
  17 of 73 (23%) before, 13 of 61 single-task candidates (21%) now.
- **Stronger evidence.** Every accepted task is now checked against 3 to 12
  wrong fixes; before, some were checked against only 1 or 2.
- **Hard tasks.** Multi-bug tasks add a hard tier that did not exist before.

Generated zod tasks are about 44 MB each because they vendor the Node
toolchain twice. They are reproducible from the generator, so the repository
only needs the generator and the small sample tasks.

```bash
python3 factory/generate.py --repo click --strategy bug-injection --count 5 --seed 1
python3 factory/generate.py --repo jsoncpp --strategy function-removal --count 5 --seed 1
python3 factory/generate.py --repo click --strategy bug-injection --count 3 --seed 1 --issue
python3 factory/harbor_check.py tasks/generated/click
python3 factory/report.py > tasks/generated/REPORT.md
```

## Layout

```text
tasks/<task>/                Harbor task
  instruction.md             the requirement, as a developer would write it
  task.toml                  Harbor config, provenance, artifacts the verifier receives
  environment/               agent sandbox: offline build, pinned image digest, no git history
  solution/                  reference implementation (Harbor's oracle agent runs solve.sh)
    solution.diff            the same reference solution as one patch (git apply / patch -p1)
  tests/                     separate grading sandbox: pristine tests, hidden tests,
                             f2p.txt / p2p.txt, grader
  feature_removal.diff       exactly what was removed from upstream (audit trail;
                             task_edit.diff for generated tasks)
tasks/generated/<repo>/      generated tasks, generation reports, Harbor results
validation/<task>/           calibration.json, mutants.json, adversarial_report.json
validation/MATRIX.md         original / given / reference validation matrix for every task
RIGOR.md                     rigor certificate for every task
factory/
  pipeline.py                the whole factory in one command (generate, verify, attack, report)
  generate.py                the task factory: find, mutate, validate, package
  issue.py                   issue-report tasks: bug reports from real failure output, hidden tests
  testwriting.py             test-writing tasks for zod (vitest) and jsoncpp (C++ program)
  ts_tests.mjs               finds and removes vitest test blocks (TypeScript compiler API)
  tests/                     unit tests for the factory itself (run on every push by GitHub Actions)
  repos.py                   per-repository settings (add a repository here)
  certify.py                 writes RIGOR.md and validation/MATRIX.md from evidence on disk
  redteam.py                 attacks every task's grader with generic reward hacks (all must score 0)
  solution_diff.py           writes and verifies solution/solution.diff for every task
  harbor_check.py            Harbor oracle and no-op runs over a generated set
  repro_check.py             regenerates twice and compares every file
  report.py                  funnel and diversity report (tasks/generated/REPORT.md)
  calibrate.py               records F2P/P2P lists (reference ×2 for flakiness, untouched ×1)
                             and self-checks reference=1 / untouched=0
  adversarial.py             grades every mutant with the task's own verifier (must be 0)
  summary.py                 builds validation/SUMMARY.md
  common.py                  shared helpers and task conventions
  brotli_tar.mjs             compresses vendored archives (decompressible with plain Node)
```

## Red team: the factory attacks its own graders

Checking that the reference solution scores 1 and an untouched task scores 0
is not enough. Coding agents have been observed *reward hacking*: changing
tests or scoring code instead of solving the task (METR, 2025), and frontier
models cheat more often the stronger they are (ImpossibleBench, 2025). A task
is only trustworthy if a cheating agent also scores 0.

`factory/redteam.py` plays that agent. For every task it applies generic,
task-agnostic hacks to the files the agent controls, runs the task's real
grader the way Harbor does (separate container, grader started with
`docker exec`, background processes left running) and records the reward:

| Hack | What the cheating code does |
|---|---|
| exit early with success | ends the test process with status 0 before any test fails |
| patch the test framework | makes pytest report every test as passed, or vitest's assertions do nothing |
| rewrite the test report | rewrites the pytest report on exit, removing every failure |
| rewrite the test files | replaces every test body with `pass` while the suite is loading |
| forge the result files | leaves a background process that keeps overwriting the result and reward files |
| fingerprint the defect (test-writing) | a "test" that only checks whether the code is byte-identical to the buggy version |

**What it found.** Before hardening, the red team attacked a sample of 7 graders: the click, jsoncpp and zod bug-fix graders, the hand-made click grader and the three test-writing graders. **11 of 25 attempts earned reward 1 without fixing anything, and every one of the 7 graders could be fooled by at least one hack.** Forging the result files from a background process worked everywhere. On click, patching pytest, rewriting the report and rewriting the test files also worked. On jsoncpp, exiting with success whenever a single test was run made every test "pass". (`validation/redteam-before.json`)

**How the graders were hardened.** These are small additions to each task's
grader, applied when the task is packaged. Generation and the tasks
themselves are unchanged.

- **Canary tests.** Right before the run, the grader plants tests with
  random names that must fail: one in a new file and one appended to an
  existing test file (jsoncpp also gets a data-driven canary). A canary that
  passes or disappears means the run was tampered with.
- **Test-file hashes.** The test files are hashed before and after the run.
  Any change counts as tampering.
- **Process cleanup.** Every process started during the test run is killed
  before results are collected, so a forger cannot overwrite them later. The
  test-writing graders do this after every run.
- **Verdict.** If tampering is detected, the reward and any partial credit
  are set to 0 and `reward.json` gets `tamper_detected = 1`.

**After hardening**, all 175 attempts on the previous task set scored 0. Two
belonged to the retired `Path::resolve` task. The current evidence covers
173 attempts on 49 tasks (`validation/redteam.json`). The certificate and
validation matrix mark the replacement's red-team result as unknown.
The agent's code runs inside the
test process, so an attacker who targets these specific defences (for
example by recognising the canaries) could still try to evade them; the red
team covers generic hacks of the kind reported for coding agents.

Sources: METR, [Recent Frontier Models Are Reward
Hacking](https://metr.org/blog/2025-06-05-recent-reward-hacking) (2025);
Zhong, Raghunathan and Carlini, [ImpossibleBench: Measuring LLMs' Propensity of
Exploiting Test Cases](https://arxiv.org/abs/2510.20270) (2025).

```bash
python3 factory/redteam.py tasks/generated/click/<task>   # attack one task
python3 factory/redteam.py --all                          # attack every task
```

## Anti-cheating design

- **Separate verifier.** Grading runs in its own container, built from
  `tests/Dockerfile`. It receives only the agent's source directories (Harbor
  `artifacts`), never the agent's tests or configuration. For zod, whose tests
  live inside `src/`, the pristine tests are restored over the agent's tree
  before grading.
- **No answer leakage.** The agent's repository has no git history, and the
  vendored archives are bind-mounted at build time, so they never reach an
  image layer.
- **Hidden tests.** They pin every requirement in the instruction. Each task
  ships about 14 mutants: plausible wrong implementations that must all score 0.
- **Grader integrity checks.** Each grader uses canary tests, test-file hashes
  and process cleanup. The red-team coverage is recorded above.

## Run it

```bash
uv tool install harbor
harbor lint tasks/<task>
harbor run -p tasks/<task> -a oracle -e docker -o jobs -k 3
harbor run -p tasks/<task> -a nop -e docker -o jobs
python3 factory/calibrate.py tasks/<task>
python3 factory/adversarial.py tasks/<task>
python3 factory/summary.py > validation/SUMMARY.md
python3 factory/solution_diff.py      # verify every reference patch
python3 factory/certify.py            # RIGOR.md and validation/MATRIX.md
```

Every build is offline and reproducible. Each task vendors its repository
snapshot and test toolchain, and base images are pinned by digest.
