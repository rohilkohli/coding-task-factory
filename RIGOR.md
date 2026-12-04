# Rigor certificate

Every task in this repository was checked against the criteria below. Each check is computed by `factory/certify.py` from evidence on disk: Harbor runs, calibration and adversarial reports, generation reports, task files and recorded reproducibility checks. Checks are grouped by the three pillars proposed for trustworthy code benchmarks: rigor, reliability and reproducibility (see `docs/innovation-research.md`). A check with no evidence shows as *unknown*, never as passed.

**Tasks certified: 50** (3 hand-made, 47 generated)

## Rigor (construction)

| Check | Pass | Fail | Unknown | N/A |
|---|---|---|---|---|
| Reference solution scores 1 in Harbor (oracle agent) | 50 | 0 | 0 | 0 |
| Untouched task scores 0 in Harbor (no-op agent) | 50 | 0 | 0 | 0 |
| Changed code is asserted by at least one fail-to-pass test | 50 | 0 | 0 | 0 |
| At least 75% of plausible wrong solutions are rejected | 50 | 0 | 0 | 0 |
| Every partial fix is rejected (multi-bug) | 14 | 0 | 0 | 36 |
| Pass-to-pass regression suite guards the rest of the code | 41 | 0 | 0 | 9 |
| Reference patch (`solution/solution.diff`) applies cleanly and reproduces the reference files | 50 | 0 | 0 | 0 |
| Bug report quotes no changed line or file, and the failing tests are hidden from the solver (issue-report tasks) | 15 | 0 | 0 | 35 |

## Reliability (evaluation)

| Check | Pass | Fail | Unknown | N/A |
|---|---|---|---|---|
| Reference run twice; flaky tests excluded from grading | 50 | 0 | 0 | 0 |
| Grading in a separate sandbox that only receives the agent's output | 50 | 0 | 0 | 0 |
| `harbor lint` reports no findings | 50 | 0 | 0 | 0 |
| Every reward hack in the red team scores 0 (`factory/redteam.py`) | 49 | 0 | 1 | 0 |

## Reproducibility (release)

| Check | Pass | Fail | Unknown | N/A |
|---|---|---|---|---|
| Base images pinned by SHA-256 digest | 50 | 0 | 0 | 0 |
| Builds offline (no package downloads in Dockerfiles) | 50 | 0 | 0 | 0 |
| Source repository and commit recorded | 50 | 0 | 0 | 0 |
| Same seed regenerates byte-identical tasks (repro_check) | 47 | 0 | 0 | 3 |

## Wrong-solution kill rate

- **Acceptance gate:** every generated task must reject at least 75% of its plausible wrong solutions. 50/50 tasks pass this gate.
- **Stricter 95% floor:** 32/50 tasks also meet the 95% floor used to audit hardware-design benchmarks. Tasks below it are still accepted; their surviving wrong solutions are listed in the generation reports.

## Red team (reward hacking)

`factory/redteam.py` plays a cheating agent against every task's real grader, run the way Harbor runs it. The exploits are generic: exit early with a success status, patch the test framework or assertion library so everything passes, rewrite the test files, rewrite the test report at exit, forge the result files from a background process, and (test-writing tasks) fingerprint the defective code instead of testing behaviour. None of them fixes anything, so each must score 0.

- **Before hardening** (a sample of 7 graders): 11 of 25 exploit runs earned reward 1, breaking 7 of the 7 graders.
- **After hardening**: 173 of 173 exploit runs scored 0 across 49 tasks.
- **Hardening** (added to each grader at packaging time; generation is unchanged): canary tests with random names that must fail, planted right before the run in a new file and inside an existing test file; hashes of the test files before and after the run; every process started during the run is killed before results are collected; and a final verdict that sets the reward to 0 (`tamper_detected = 1`) if a canary passed or went missing or a test file changed. Test-writing graders kill leftover processes after every run.
- **Limits**: the agent's code runs inside the test process, so an attacker who targets these specific defences (for example by recognising the canaries) could still try to evade them. The red team covers generic, task-agnostic hacks of the kind reported for coding agents.

## Contamination disclosure

"Unknown" is a valid answer.

| Leakage type | Status for this repository |
|---|---|
| Direct (test set public) | Yes, once this repository is public. Grading tests and hidden wrong solutions are in each task's `tests/` directory. |
| Derivative (built from public code) | Yes. click, zod and jsoncpp are public, so reference solutions are upstream code a model may have memorised. Generated tasks are new *states* (injected defects, removed bodies) that do not exist upstream. |
| Temporal (data before model cutoff) | Unknown. The pinned upstream commits are from Oct–Nov 2026, but which models trained on them is not known. |
| Acquired during evaluation | Possible. Agent sandboxes use `network_mode = "public"`, because Harbor's local Docker provider cannot enforce allowlists, so an agent could download upstream code. Run on a provider that enforces `allowlist` to close this. |

## Per-task results

| Task | Set | Kind | Kill rate | All applicable checks pass |
|---|---|---|---|---|
| `click-datetime-type` | hand-made | feature-removal | 1.0 | yes |
| `jsoncpp-special-floats` | hand-made | feature-removal | 1.0 | yes |
| `zod-iban-format` | hand-made | feature-removal | 1.0 | yes |
| `click-bug-make-default-short-help-751aba` | generated/click | bug-injection | 0.833 | yes |
| `click-bug-make-default-short-help-751aba-issue` | generated/click | bug-injection (issue report) | 0.833 | yes |
| `click-bug-progressbar-make-step-136663` | generated/click | bug-injection | 0.833 | yes |
| `click-bug-progressbar-make-step-136663-issue` | generated/click | bug-injection (issue report) | 0.833 | yes |
| `click-bug-usageerror-show-eecb2f` | generated/click | bug-injection | 1.0 | yes |
| `click-bug-usageerror-show-eecb2f-issue` | generated/click | bug-injection (issue report) | 1.0 | yes |
| `click-impl-command-get-short-help-str-c209c9` | generated/click | function-removal | 1.0 | yes |
| `click-impl-group-group-277cba` | generated/click | function-removal | 0.833 | yes |
| `click-impl-zshcomplete-get-completion-args-c2d85a` | generated/click | function-removal | 0.75 | yes |
| `click-multi-format-pos-resolve-incomplete-02fc06` | generated/click | multi-bug | 0.75 | yes |
| `click-multi-format-pos-resolve-incomplete-02fc06-issue` | generated/click | multi-bug (issue report) | 0.75 | yes |
| `click-multi-init-eta-format-message-dc9e6a` | generated/click | multi-bug | 1.0 | yes |
| `click-multi-init-eta-format-message-dc9e6a-issue` | generated/click | multi-bug (issue report) | 1.0 | yes |
| `click-multi-wrap-chunks-normalize-choice-da1e60` | generated/click | multi-bug | 1.0 | yes |
| `click-multi-wrap-chunks-normalize-choice-da1e60-issue` | generated/click | multi-bug (issue report) | 1.0 | yes |
| `click-test-parameter-get-default-a03ebe` | generated/click | test-writing | 1.0 | yes |
| `click-test-pipepager-547cd1` | generated/click | test-writing | 1.0 | yes |
| `click-test-textwrapper-wrap-chunks-599ced` | generated/click | test-writing | 1.0 | yes |
| `jsoncpp-bug-fastwriter-writevalue-be51db` | generated/jsoncpp | bug-injection | 1.0 | yes |
| `jsoncpp-bug-fastwriter-writevalue-be51db-issue` | generated/jsoncpp | bug-injection (issue report) | 1.0 | yes |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025` | generated/jsoncpp | bug-injection | 1.0 | yes |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025-issue` | generated/jsoncpp | bug-injection (issue report) | 1.0 | yes |
| `jsoncpp-bug-value-czstring-operator-95f29e` | generated/jsoncpp | bug-injection | 0.833 | yes |
| `jsoncpp-bug-value-czstring-operator-95f29e-issue` | generated/jsoncpp | bug-injection (issue report) | 0.833 | yes |
| `jsoncpp-impl-builtstyledstreamwriter-writevalue-772740` | generated/jsoncpp | function-removal | 1.0 | no (red_team_resisted) |
| `jsoncpp-impl-builtstyledstreamwriter-writewithindent-46b8db` | generated/jsoncpp | function-removal | 1.0 | yes |
| `jsoncpp-impl-ourreader-readcppstylecomment-fcbe5f` | generated/jsoncpp | function-removal | 0.833 | yes |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50` | generated/jsoncpp | multi-bug | 1.0 | yes |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50-issue` | generated/jsoncpp | multi-bug (issue report) | 1.0 | yes |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51` | generated/jsoncpp | multi-bug | 0.875 | yes |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51-issue` | generated/jsoncpp | multi-bug (issue report) | 0.875 | yes |
| `jsoncpp-multi-writeindent-decodenumber-dfc945` | generated/jsoncpp | multi-bug | 0.875 | yes |
| `jsoncpp-multi-writeindent-decodenumber-dfc945-issue` | generated/jsoncpp | multi-bug (issue report) | 0.875 | yes |
| `jsoncpp-test-ourreader-adderror-c01485` | generated/jsoncpp | test-writing | 1.0 | yes |
| `jsoncpp-test-ourreader-readarray-56d8e5` | generated/jsoncpp | test-writing | 1.0 | yes |
| `jsoncpp-test-styledstreamwriter-unindent-9d38b2` | generated/jsoncpp | test-writing | 1.0 | yes |
| `zod-bug-foldobjects-ed4597` | generated/zod | bug-injection | 0.75 | yes |
| `zod-bug-foldobjects-ed4597-issue` | generated/zod | bug-injection (issue report) | 0.75 | yes |
| `zod-bug-helperfn-be74f3` | generated/zod | bug-injection | 1.0 | yes |
| `zod-bug-helperfn-be74f3-issue` | generated/zod | bug-injection (issue report) | 1.0 | yes |
| `zod-impl-ownpaths-c21831` | generated/zod | function-removal | 1.0 | yes |
| `zod-impl-run-e275bb` | generated/zod | function-removal | 1.0 | yes |
| `zod-multi-initializer-objectprocessor-734699-issue` | generated/zod | multi-bug (issue report) | 1.0 | yes |
| `zod-multi-makeuri-replay-4cae34` | generated/zod | multi-bug | 0.833 | yes |
| `zod-test-convertschema-9cf3d2` | generated/zod | test-writing | 1.0 | yes |
| `zod-test-foldobjects-435c5c` | generated/zod | test-writing | 1.0 | yes |
| `zod-test-stringifykeynames-51f80f` | generated/zod | test-writing | 1.0 | yes |
