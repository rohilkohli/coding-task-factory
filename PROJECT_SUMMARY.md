# Coding Task Factory: project summary

Status as of **6 December 2026**.
Innodata AI Hackathon 2026, Track 1, Challenge 01 "Coding Task Factory".
Prototype submission closes **6 December 2026, 11:59 PM IST**.

This file records what has been built, the current numbers, the known issues
(including the ones found by an external audit on 2 December) and what is
still pending.

---

## 1. The challenge in one paragraph

Build a **reusable factory** that takes a codebase and automatically produces
realistic software-development tasks for AI coding agents. Each task package
needs a requirement, a working reference solution, tests for the change and
regression tests, plus evidence that the task is solvable and its tests are
reliable. The compulsory repositories are **pallets/click** (Python),
**colinhacks/zod** (TypeScript) and **open-source-parsers/jsoncpp** (C++). The
task format is **Harbor**. Judging weights:

| Criterion | Weight |
|---|---|
| Working implementation, repeatable | 25% |
| Accuracy and validation evidence | 25% |
| Meaningful variation | 20% |
| Originality and engineering judgment | 15% |
| Practical impact and communication | 15% |

The submission needs a public GitHub repository, a demo video link and a deck
in the organisers' template. Finalists are announced 7 to 14 December, and the
demo day is 20 December.

---

## 2. What has been achieved

### 2.1 The factory

One pipeline (`factory/generate.py`) works on all three repositories. A
repository is one entry in `factory/repos.py` plus a grader template. For each
candidate task it:

1. **Finds code to change** with each language's own parser: Python `ast` and
   `tokenize`, the TypeScript compiler API, and a C++ lexer with brace matching.
   Mutations never land in strings or comments.
2. **Changes the code** (injects a bug, removes a function body, combines
   bugs, and so on; see 2.2).
3. **Screens it** with the project's real test suite in a separate grader
   container. A candidate is rejected if no test notices the change, if it
   breaks too much of the suite, if it fails to build or if it hangs.
4. **Records fail-to-pass and pass-to-pass tests** from two reference runs (so
   flaky tests are excluded) plus the candidate run. For function removal,
   at least three distinct tests must pass on the reference and fail on the stub.
5. **Attacks it with wrong answers.** Plausible wrong fixes (operator swaps,
   deleted statements, partial fixes) must score 0. A task needs at least 3
   wrong fixes, and at least 75% of them must be rejected.
6. **Packages a Harbor task**: instruction, starting code (offline,
   deterministic archive, image pinned by digest), reference solution (files
   plus `solution/solution.diff`), a separate grader, provenance in
   `task.toml` and a static difficulty score.

### 2.2 Task kinds (5)

| Kind | What the solver must do |
|---|---|
| Bug fix (`bug-injection`) | find and fix an injected regression; the failing tests are listed |
| Implement a function (`function-removal`) | rebuild a missing function using its signature, a concrete example and an edge case taken from upstream tests |
| Multi-bug fix (`multi-bug`) | fix 2 to 3 independent bugs; every partial fix scores 0 (per-defect partial credit is also reported) |
| Write a test (`test-writing`) | write a regression test that fails on the bug, passes on the fix and rejects at least 75% of hidden wrong implementations |
| Fix from a bug report (`--issue`) | the instruction is a user-style bug report (reproduction, what happens, what was expected) built from real failure output; the failing tests are removed from the solver's copy |

There are also 3 **hand-made feature tasks**: click `DateTime` type, zod IBAN
validation, and jsoncpp special floats.

### 2.3 Current release (50 tasks)

| Task type | click (Python) | jsoncpp (C++) | zod (TypeScript) | Total |
|---|---:|---:|---:|---:|
| Hand-made features | 1 | 1 | 1 | 3 |
| Bug fix (tests listed) | 3 | 3 | 2 | 8 |
| Bug fix from a bug report | 3 | 3 | 2 | 8 |
| Multi-bug fix (tests listed) | 3 | 3 | 1 | 7 |
| Multi-bug fix from a bug report | 3 | 3 | 1 | 7 |
| Implement a function | 3 | 3 | 2 | 8 |
| Write a test | 3 | 3 | 3 | 9 |
| **Total** | **19** | **19** | **12** | **50** |

- **Funnel:** 47 generated tasks accepted from 308 candidates. The most common
  recorded rejections were 65 undetected, 57 with too few wrong fixes and
  42 with weak tests. The JsonCpp run also rejected one function with too few target tests.
  Every rejection reason is recorded in `tasks/generated/REPORT.md`.
- **Difficulty (static estimate):** 9 easy, 23 medium, 15 hard.
- **Coverage:** 19 source files and 40 distinct functions.
- 14 of the 15 bug-report tasks share their defect with a "tests listed"
  task, so the same bug exists in two forms (symptoms only, or failing tests
  listed).

### 2.4 Validation evidence

| Evidence | Result | Where |
|---|---|---|
| Harbor oracle = 1 and no-op = 0 | 47/47 generated and 3/3 hand-made (oracle ×3) | `tasks/generated/*/harbor-check.json`, `jobs/` (local) |
| Three-state validation matrix (original passes, given code fails, reference passes) | 50/50 | `validation/MATRIX.md` |
| Reference patch applies and reproduces the reference files | 50/50 | `validation/solution-diffs.json` |
| Wrong solutions rejected | 50/50 meet the 75% gate and 32/50 meet a 95% floor | `RIGOR.md` |
| Hand-made tasks: hidden tests versus upstream tests | 42/42 mutants rejected (upstream tests alone: 29/42) | `validation/SUMMARY.md` |
| Same seed gives byte-identical tasks | 22/22 batches | `validation/repro-checks.json` |
| Rigor certificate (16 checks across rigor, reliability and reproducibility) | 49/50 pass every applicable check. The replacement has one unknown red-team result. | `RIGOR.md` |
| `harbor lint` | clean | `RIGOR.md` |
| Factory unit tests | 48 checks, including release exit codes, task counts and examples derived from target tests | `factory/tests/`, `.github/workflows/` |

On 3 December, fresh-clone Harbor runs verified all nine test-writing tasks.
All nine reference submissions scored 1 and all nine empty submissions scored 0.

On 6 December, regenerating the three function-removal batches with seed 1
changed only the instructions inside the eight task folders. In fresh clones,
all eight reference solutions scored 1 and all eight untouched tasks scored 0.
[Harbor verification run](https://github.com/rohilkohli/coding-task-factory/actions/runs/47653660559)

### 2.5 Red team: the factory attacks its own graders

`factory/redteam.py` plays a cheating agent against each task's real grader:

- exit early with success;
- patch the test framework or assertion library;
- rewrite the test report;
- rewrite the test files;
- forge the result files from a background process;
- (test-writing) fingerprint the defective code.

| | Cheating attempts that earned reward 1 |
|---|---|
| Before hardening (sample of 7 graders) | **11 of 25**; every sampled grader could be fooled |
| After hardening, previous release | **0 of 175** |
| Current release, 49 tasks with recorded evidence | **0 of 173** |

The retired `Path::resolve` package accounted for two of the previous attempts.
The new JsonCpp task has no recorded red-team result.

The hardening is added to each grader at packaging time. Generation itself is
unchanged.

- **Canary tests:** random-named tests that must fail.
- **Test-file hashes:** taken before and after the run.
- **Process cleanup:** every process started during the run is killed.
- **Verdict:** the reward is set to 0 with `tamper_detected = 1` on any
  tampering.

Background: METR (2025) reported models modifying tests and scoring code;
*ImpossibleBench* (2025) found that frontier models cheat on test cases, and
stronger models more often.

### 2.6 Tooling and documentation

- `factory/pipeline.py`: the whole factory in one command (generate, patches,
  Harbor, red team, repro, report).
- `factory/certify.py`: writes `RIGOR.md` and `validation/MATRIX.md` from
  evidence on disk. It includes a contamination disclosure.
- `factory/solution_diff.py`, `factory/harbor_check.py`,
  `factory/repro_check.py`, `factory/report.py`.
- `README.md` is a plain-language overview with a five-minute check;
  `docs/technical-guide.md` has the full technical detail.
- `docs/` holds research briefs (three rounds, using the scientific-agent-skills
  paper-lookup workflow).

---

## 3. Findings from the 2 December 2026 audit

An independent engineering audit by OpenAI Codex reviewed commit `e55267d`. All three findings
below were reproduced in a fresh, disposable clone. GitHub was not changed
during the check.

### 3.1 Missing reference folders in the audited test-writing tasks

Each test-writing grader expects a folder `tests/variants/reference/` for the
correct code. The audited release left it empty. Git omitted it from every
published test-writing package, although it existed in the working copy.

| Task (fresh clone) | Correct test | Empty submission | Note |
|---|---:|---:|---|
| `click-test-pipepager-547cd1` | 0 | 0 | bug detected, 6/6 wrong versions rejected, but "not valid" |
| `jsoncpp-test-ourreader-readarray-56d8e5` | 0 | 0 | 4/5 rejected |
| `zod-test-convertschema-9cf3d2` | 0 | 0 | 3/3 rejected |

The fix in `afd05ab` added a tracked marker to every variant. All nine
test-writing tasks then passed in fresh clones. The certificate now rejects
empty task directories and missing test-writing reference folders.

### 3.2 The retired `Path::resolve` task accepted a wrong answer

`jsoncpp-impl-path-resolve-087a97` had a single target test. An
implementation that treated a stored `null` as missing scored 1 in the audit.

| Submission | Reward | `.present` / `.missing` / `.ordinary` |
|---|---:|---|
| starting stub | 0 | — |
| reference | 1 | `null` / `"fallback"` / `"found"` |
| stored `null` treated as missing | **1** | **`"fallback"`** / `"fallback"` / `"found"` |

The generator now rejects this candidate as `too-few-target-tests` (1 of 3
required). Its replacement, `jsoncpp-impl-builtstyledstreamwriter-writevalue-772740`,
has 76 target tests and 264 regression tests. In a fresh clone it scored
oracle 1 and no-op 0, and the generator rejected all 6 sampled wrong
implementations. All eight reconstruction tasks have at least 5 target tests.
Two JsonCpp runs reproduced all 48 files across 3 tasks. Click's 3 and Zod's
2 task folders regenerated byte for byte.

### 3.3 Release checks in the audited version could report success on failure

- `generate.py` wrote every task, then crashed (exit code 1) when `--out` was
  outside the project folder.
- `repro_check.py` used temporary folders outside the project and ignored the
  generator's exit code and the requested task count. The 22 recorded
  comparisons covered the files written before the crash.
- `certify.py` exited with code 1 for an empty task directory or missing
  test-writing reference folder. Other failed or unknown checks could still
  produce a zero exit code.

The generator now prints an absolute report path for output outside the project.
Repeatability checks both generator exit codes and counts task folders containing
`task.toml` in each run. Certification writes the per-task reports and exits 1
for any failed or unknown check. It returned 0 on release `2b0fa3f`, where all
50 tasks had passing results. After the JsonCpp replacement it named the
missing red-team result for `BuiltStyledStreamWriter::writeValue`. That result
was recorded on 6 Dec (2 of 2 attempts scored 0), and certification now passes
50/50 with exit code 0.

### 3.4 Honest limitations (design level)

- **The bugs are artificial.** Generated bugs are mostly single-token changes
  or deleted statements, which are less varied than real-world bugs.
- **Few new-feature tasks.** Only the 3 hand-made tasks are true new
  features. "Implement a function" asks for code that already exists upstream,
  which models may have memorised. All 8 reconstruction prompts now give
  an example and an edge case drawn from the tests that fail on the stub.
- **Difficulty has not been measured on a real AI agent.** The labels are
  static estimates.
- **The sandbox can reach the internet.** Harbor's local Docker provider
  cannot block network access, so an agent could download the upstream code.
  This is disclosed in `RIGOR.md`.
- **Scale and reuse.** The batch is small (47 generated), and the zod suite is
  slow. Adding a new repository still needs a hand-written grader template.
- **Red-team limits.** The red team covers generic hacks. An attacker who
  targets these specific defences (for example, by recognising the canaries)
  could still try to evade them.

---

## 4. Pending work

### Before the submission deadline (6 December)

| # | Item | Acceptance test | Status |
|---|---|---|---|
| A | Preserve the reference folders in all 9 test-writing packages | All 9 fresh-clone Harbor runs scored oracle 1 and no-op 0. The task tree contained no empty directories. | Complete, `afd05ab` and `2b0fa3f` |
| B | Require at least 3 target tests for function removal and replace `Path::resolve` | All 8 packages meet the minimum. The replacement passed fresh-clone Harbor and the JsonCpp batch repeated byte for byte. | Complete. Replacement red-team result recorded on 6 Dec: 2/2 attempts scored 0. |
| C | Make generation, repeatability and certification report their actual outcomes | External output exited 0. A batch that produced 0 of 1 requested tasks exited 1 in the repeatability check. All 22 published batches reproduced. | Complete. Certification passes on the current release: 50/50 tasks, exit code 0. |
| D | Demo video (mandatory) | shows a task being generated, the starting code scoring 0, the reference scoring 1, a wrong answer scoring 0 and the red team | Complete: https://youtu.be/BQDplBgXFk0 (3 min 44 s). Shows generation, the do-nothing agent scoring 0, the reference scoring 1 and the red team; wrong-answer rejection is shown in the generation log and the validation matrix. |
| E | Deck in the organisers' template (mandatory) | template followed; validation matrix, red team before/after, honest limits and finals plan included | Complete: 14 slides, including the problem and a sector-by-sector breakdown. |
| F | Submit: public repository link, video link, deck, prototype brief | submitted before 6 Dec, 11:59 PM IST | Complete: submitted on 6 Dec. |
| G | Deployed working prototype (requested for shortlisted teams) | evaluators can use it from a link, with nothing to install | Complete: https://rohilkohli.github.io/coding-task-factory/ (source in `site/`). A live factory page makes a new click task in the browser with the factory's own code. The live grader uses the Docker grader's reward rule and integrity checks: click tasks run their real pytest suite in the browser; jsoncpp fix tasks are built and run on Compiler Explorer (unit tests). A *Try a cheat* button shows a reward hack scoring 0. Each live task was checked in a headless browser before publishing (reference 1, code as given 0). The site also shows all 50 tasks with their validation records. |

### Valuable if time allows

- Independent behavioural checks for generated features (start with the three
  `Path::resolve` lookups).
- A clean-checkout demo job in CI: one generated requirement, starter 0,
  reference 1, a wrong answer 0.
- Graders that run the pristine baseline themselves, so they never depend on a
  directory existing.

### For the finals (AI credits are provided to finalists)

- Run real AI agents on the tasks to measure difficulty and discrimination.
- Use an LLM to write realistic new-feature requests and hidden behavioural
  checks.
- Run on a Harbor provider that enforces network isolation, to close the
  "download the answer" path.
- Prove reuse on a fourth repository.

---

## 5. Timeline of the work

| Date | Commit | What was added |
|---|---|---|
| 26 Nov | `4ffdca8` | First release: Harbor setup, 3 hand-made feature tasks, validation (calibration, adversarial mutants), generator (bug injection, function removal) |
| 26 Nov | `0cc1696` | Round-2 research (paper lookup) |
| 26 Nov | `cac2100` | Statement-deletion wrong fixes, multi-bug tasks, static difficulty score |
| 27 Nov | `1a74ce3` | Round-3 innovation research |
| 27 Nov | `32fb110` | Test-writing tasks (click), per-defect partial credit, rigor certificate |
| 1 Dec | `c30fff2` | Reference patch (`solution.diff`) for every task, validation matrix |
| 1 Dec | `89237f3` | Bug-report (issue) tasks built from real failure output, with hidden tests |
| 1 Dec | `75454e1` | Test-writing tasks for zod and jsoncpp |
| 1 Dec | `e55267d` | Red team and grader hardening; one-command pipeline; factory unit tests and CI |
| 2 Dec | this file | External audit verified; project summary |
| 3 Dec | `afd05ab`, `2b0fa3f` | Fixed and verified all 9 test-writing packages in fresh clones |
| 4 Dec | `e0a6d73` and the updated batch | Added the target-test minimum and replaced `Path::resolve` |
| 5 Dec | `a53f10e` | Enforced release exit codes and verified all 22 repeatability batches across 47 generated tasks |

Before building, the team reviewed the K-Dense scientific-agent-skills
repository and the hackathon brief. Challenge 01 was chosen, and the kickoff
session (19 November) set the requirements: a reusable pipeline, the task
anatomy (requirement, reference code, tests), the validation matrix and the
judging weights.

---

## 6. How to check it yourself

```bash
python3 -m pytest factory/tests -q                     # factory unit tests
python3 factory/solution_diff.py                       # reference patches (50/50)
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a oracle -e docker
python3 factory/redteam.py tasks/generated/click/click-bug-usageerror-show-eecb2f
python3 factory/pipeline.py --repo click               # the whole factory for one repository
```

The key files are `README.md` (overview), `docs/technical-guide.md` (full detail), `tasks/generated/REPORT.md` (funnel
and diversity), `validation/MATRIX.md` (per-task validation), `RIGOR.md`
(certificate, red team and contamination disclosure) and
`validation/redteam.json` / `validation/redteam-before.json` (red-team runs).

---

## 7. Working conventions

- Commits are authored as `rohilkohli` with the GitHub noreply address.
- Builds are offline: dependencies are vendored and base images pinned by
  digest.
- Harbor runs use the local Docker provider (`network_mode = "public"`; see
  3.4).
- GitHub changes are made only with the owner's approval.
