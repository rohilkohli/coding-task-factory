# Generated tasks

## Funnel

| Repo | Strategy | Seed | Candidates tried | Accepted | Rejections | Time |
|---|---|---|---|---|---|---|
| click | bug-injection, issue report | 1 | 9 | 3 | 3 undetected | 0.0 min (cached re-run) |
| click | bug-injection | 1 | 4 | 3 | 1 undetected | 0.0 min (cached re-run) |
| click | function-removal | 1 | 14 | 3 | 4 weak-tests, 3 hangs, 2 too-few-wrong-fixes, 1 too-broad | 0.0 min (cached re-run) |
| click | multi-bug (2 bugs), issue report | 1 | 3 | 2 | no rejected groups; single-bug pool: 6 validated from 18 (6 undetected, 2 too-few-wrong-fixes, 1 weak-tests) | 0.1 min (cached re-run) |
| click | multi-bug (2 bugs) | 1 | 3 | 2 | no rejected groups; single-bug pool: 6 validated from 18 (6 undetected, 2 too-few-wrong-fixes, 1 weak-tests) | 0.0 min (cached re-run) |
| click | multi-bug (3 bugs), issue report | 1 | 2 | 1 | no rejected groups; single-bug pool: 6 validated from 15 (4 undetected, 2 too-few-wrong-fixes, 1 hangs, 1 weak-tests) | 0.5 min (cached re-run) |
| click | multi-bug (3 bugs) | 1 | 2 | 1 | no rejected groups; single-bug pool: 6 validated from 14 (3 undetected, 2 too-few-wrong-fixes, 1 hangs, 1 weak-tests) | 0.4 min (cached re-run) |
| click | test-writing | 1 | 8 | 3 | 3 oracle-not-rigorous, 1 cheat-test-passes, 1 oracle-invalid; single-bug pool: 9 validated from 20 (6 undetected, 2 weak-tests) | 10.9 min |
| jsoncpp | bug-injection, issue report | 1 | 20 | 3 | 5 weak-tests, 4 too-few-wrong-fixes, 4 undetected, 3 build-failure | 0.9 min |
| jsoncpp | bug-injection | 1 | 13 | 3 | 3 too-few-wrong-fixes, 3 undetected, 2 build-failure, 2 weak-tests | 0.6 min |
| jsoncpp | function-removal | 1 | 11 | 3 | 3 weak-tests, 2 too-broad, 1 hangs, 1 too-few-target-tests, 1 too-few-wrong-fixes | 4.5 min |
| jsoncpp | multi-bug (2 bugs), issue report | 1 | 3 | 2 | 1 issue-no-reproduction; single-bug pool: 6 validated from 33 (8 undetected, 7 too-few-wrong-fixes, 6 weak-tests, 2 build-failure, 2 too-broad, 1 hangs) | 0.0 min (cached re-run) |
| jsoncpp | multi-bug (2 bugs) | 1 | 3 | 2 | no rejected groups; single-bug pool: 6 validated from 33 (8 undetected, 7 too-few-wrong-fixes, 6 weak-tests, 2 build-failure, 2 too-broad, 1 hangs) | 0.1 min (cached re-run) |
| jsoncpp | multi-bug (3 bugs), issue report | 1 | 2 | 1 | 1 issue-no-reproduction; single-bug pool: 6 validated from 42 (11 too-few-wrong-fixes, 10 weak-tests, 7 undetected, 4 too-broad, 2 build-failure) | 0.1 min (cached re-run) |
| jsoncpp | multi-bug (3 bugs) | 1 | 2 | 1 | no rejected groups; single-bug pool: 6 validated from 42 (11 too-few-wrong-fixes, 10 weak-tests, 7 undetected, 4 too-broad, 2 build-failure) | 0.0 min (cached re-run) |
| jsoncpp | test-writing | 1 | 3 | 3 | no rejected groups; single-bug pool: 9 validated from 40 (12 too-few-wrong-fixes, 9 undetected, 4 weak-tests, 3 too-broad, 2 build-failure) | 9.4 min |
| zod | bug-injection, issue report | 1 | 6 | 2 | 3 undetected, 1 issue-tests-not-removable | 0.4 min (cached re-run) |
| zod | bug-injection | 1 | 6 | 2 | 3 undetected | 6.8 min |
| zod | function-removal | 1 | 15 | 2 | 7 too-few-wrong-fixes, 5 weak-tests, 1 too-broad | 13.6 min |
| zod | multi-bug (2 bugs), issue report | 1 | 2 | 1 | 1 issue-tests-not-removable; single-bug pool: 4 validated from 13 (5 undetected, 3 too-few-wrong-fixes) | 1.2 min |
| zod | multi-bug (2 bugs) | 1 | 2 | 1 | no rejected groups; single-bug pool: 4 validated from 13 (5 undetected, 3 too-few-wrong-fixes) | 0.1 min (cached re-run) |
| zod | test-writing | 1 | 7 | 3 | 2 tests-not-removable, 1 cheat-test-passes, 1 oracle-not-rigorous; single-bug pool: 9 validated from 35 (14 undetected, 7 too-few-wrong-fixes, 4 weak-tests, 1 hangs) | 76.7 min |

**Total: 47 tasks accepted from 308 candidates.** Issue-report versions are built from the same candidates as the plain runs, so they add tasks but no new candidates. Rejection reasons:
- 65 × undetected: no test notices the change
- 1 × too-few-target-tests: too few stable tests fail when the function body is removed
- 13 × too-broad: change breaks too much of the suite
- 8 × build-failure: code no longer builds/loads
- 7 × hangs: run exceeded the time limit (hang or extreme slowdown)
- 42 × weak-tests: tests accept too many wrong fixes
- 57 × too-few-wrong-fixes: fewer than 3 wrong fixes could be built
- 2 × tests-not-removable: test-writing: the failing tests could not be removed cleanly from the agent's copy
- 1 × oracle-invalid: test-writing: reference test does not pass/fail as required
- 4 × oracle-not-rigorous: test-writing: reference test rejects too few wrong implementations
- 2 × cheat-test-passes: test-writing: a cheating test (no assertion / always fails / source peek) would earn credit
- 2 × issue-no-reproduction: issue report: no failing test gives a short reproduction with a usable failure message that does not reveal the fix
- 2 × issue-tests-not-removable: issue report: some failing tests could not be removed cleanly from the solver's copy

### Function-removal candidates rejected for too few target tests

- jsoncpp `Path::resolve` (1 of 3 required target tests)

## Accepted tasks

| Task | Language | Kind | Function(s) | Change | Locations | F2P | P2P | Wrong fixes rejected | Difficulty (score) |
|---|---|---|---|---|---|---|---|---|---|
| `click-bug-make-default-short-help-751aba` | python | bug-injection | `_make_default_short_help` | `and` -> `or` | 1 | 31 | 2572 | 5/6 | easy (-1) |
| `click-bug-make-default-short-help-751aba-issue` | python | bug-injection (issue report) | `_make_default_short_help` | `and` -> `or` | 1 | 31 | 2572 | 5/6 | easy (0) |
| `click-bug-progressbar-make-step-136663` | python | bug-injection | `ProgressBar.make_step` | `and` -> `or` | 1 | 2 | 2601 | 5/6 | medium (1) |
| `click-bug-progressbar-make-step-136663-issue` | python | bug-injection (issue report) | `ProgressBar.make_step` | `and` -> `or` | 1 | 2 | 2601 | 5/6 | medium (2) |
| `click-bug-usageerror-show-eecb2f` | python | bug-injection | `UsageError.show` | `is not` -> `is` | 1 | 37 | 2566 | 6/6 | easy (-1) |
| `click-bug-usageerror-show-eecb2f-issue` | python | bug-injection (issue report) | `UsageError.show` | `is not` -> `is` | 1 | 37 | 2566 | 6/6 | easy (0) |
| `click-impl-command-get-short-help-str-c209c9` | python | function-removal | `Command.get_short_help_str` | body removed (9 lines) | 1 | 30 | 2573 | 3/3 | medium (1) |
| `click-impl-group-group-277cba` | python | function-removal | `Group.group` | body removed (20 lines) | 1 | 7 | 2596 | 5/6 | medium (2) |
| `click-impl-zshcomplete-get-completion-args-c2d85a` | python | function-removal | `ZshComplete.get_completion_args` | body removed (8 lines) | 1 | 5 | 2598 | 3/4 | medium (1) |
| `click-multi-format-pos-resolve-incomplete-02fc06` | python | multi-bug | `ProgressBar.format_pos, _resolve_incomplete` | ProgressBar.format_pos: `is not` -> `is`; _resolve_incomplete: `and` -> `or` | 2 | 33 | 2570 | 6/8 (incl. 2 partial) | hard (3) |
| `click-multi-format-pos-resolve-incomplete-02fc06-issue` | python | multi-bug (issue report) | `ProgressBar.format_pos, _resolve_incomplete` | ProgressBar.format_pos: `is not` -> `is`; _resolve_incomplete: `and` -> `or` | 2 | 33 | 2570 | 6/8 (incl. 2 partial) | hard (4) |
| `click-multi-init-eta-format-message-dc9e6a` | python | multi-bug | `HelpFormatter.__init__, ProgressBar.eta, MissingParameter.format_message` | HelpFormatter.__init__: `0` -> `1`; ProgressBar.eta: `-` -> `+`; MissingParameter.format_message: `is not` -> `is` | 3 | 46 | 2557 | 12/12 (incl. 6 partial) | hard (5) |
| `click-multi-init-eta-format-message-dc9e6a-issue` | python | multi-bug (issue report) | `HelpFormatter.__init__, ProgressBar.eta, MissingParameter.format_message` | HelpFormatter.__init__: `0` -> `1`; ProgressBar.eta: `-` -> `+`; MissingParameter.format_message: `is not` -> `is` | 3 | 46 | 2557 | 12/12 (incl. 6 partial) | hard (6) |
| `click-multi-wrap-chunks-normalize-choice-da1e60` | python | multi-bug | `TextWrapper._wrap_chunks, Choice.normalize_choice` | TextWrapper._wrap_chunks: `+` -> `-`; Choice.normalize_choice: `and` -> `or` | 2 | 290 | 2313 | 8/8 (incl. 2 partial) | hard (3) |
| `click-multi-wrap-chunks-normalize-choice-da1e60-issue` | python | multi-bug (issue report) | `TextWrapper._wrap_chunks, Choice.normalize_choice` | TextWrapper._wrap_chunks: `+` -> `-`; Choice.normalize_choice: `and` -> `or` | 2 | 290 | 2313 | 8/8 (incl. 2 partial) | hard (4) |
| `click-test-parameter-get-default-a03ebe` | python | test-writing | `Parameter.get_default` | `and` -> `or` | 1 | 1 | 0 | 3/3 cheat tests; hidden wrong impls: 5, reference test rigor 1.0 | hard (3) |
| `click-test-pipepager-547cd1` | python | test-writing | `_pipepager` | `and` -> `or` | 1 | 6 | 0 | 3/3 cheat tests; hidden wrong impls: 6, reference test rigor 1.0 | medium (2) |
| `click-test-textwrapper-wrap-chunks-599ced` | python | test-writing | `TextWrapper._wrap_chunks` | `1` -> `2` | 1 | 10 | 0 | 3/3 cheat tests; hidden wrong impls: 6, reference test rigor 1.0 | medium (2) |
| `jsoncpp-bug-fastwriter-writevalue-be51db` | cpp | bug-injection | `FastWriter::writeValue` | `!=` -> `==` | 1 | 5 | 335 | 6/6 | easy (0) |
| `jsoncpp-bug-fastwriter-writevalue-be51db-issue` | cpp | bug-injection (issue report) | `FastWriter::writeValue` | `!=` -> `==` | 1 | 5 | 335 | 6/6 | medium (1) |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025` | cpp | bug-injection | `OurReader::getLocationLineAndColumn` | `==` -> `!=` | 1 | 1 | 339 | 6/6 | medium (1) |
| `jsoncpp-bug-ourreader-getlocationlineandcolumn-e0d025-issue` | cpp | bug-injection (issue report) | `OurReader::getLocationLineAndColumn` | `==` -> `!=` | 1 | 1 | 339 | 6/6 | medium (2) |
| `jsoncpp-bug-value-czstring-operator-95f29e` | cpp | bug-injection | `Value::CZString::operator==` | removed `!` | 1 | 52 | 288 | 5/6 | easy (-1) |
| `jsoncpp-bug-value-czstring-operator-95f29e-issue` | cpp | bug-injection (issue report) | `Value::CZString::operator==` | removed `!` | 1 | 52 | 288 | 5/6 | easy (0) |
| `jsoncpp-impl-builtstyledstreamwriter-writevalue-772740` | cpp | function-removal | `BuiltStyledStreamWriter::writeValue` | body removed (59 lines) | 1 | 76 | 264 | 6/6 | medium (2) |
| `jsoncpp-impl-builtstyledstreamwriter-writewithindent-46b8db` | cpp | function-removal | `BuiltStyledStreamWriter::writeWithIndent` | body removed (4 lines) | 1 | 28 | 312 | 3/3 | medium (1) |
| `jsoncpp-impl-ourreader-readcppstylecomment-fcbe5f` | cpp | function-removal | `OurReader::readCppStyleComment` | body removed (11 lines) | 1 | 69 | 271 | 5/6 | medium (1) |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50` | cpp | multi-bug | `StyledStreamWriter::unindent, Value::isConvertibleTo, Reader::readArray` | StyledStreamWriter::unindent: `>=` -> `<=`; Value::isConvertibleTo: `&&` -> `\|\|`; Reader::readArray: `true` -> `false` | 3 | 44 | 296 | 12/12 (incl. 6 partial) | hard (5) |
| `jsoncpp-multi-unindent-isconvertibleto-readarray-bd1d50-issue` | cpp | multi-bug (issue report) | `StyledStreamWriter::unindent, Value::isConvertibleTo, Reader::readArray` | StyledStreamWriter::unindent: `>=` -> `<=`; Value::isConvertibleTo: `&&` -> `\|\|`; Reader::readArray: `true` -> `false` | 3 | 44 | 296 | 12/12 (incl. 6 partial) | hard (6) |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51` | cpp | multi-bug | `StyledStreamWriter::writeArrayValue, Reader::readNumber` | StyledStreamWriter::writeArrayValue: `==` -> `!=`; Reader::readNumber: `==` -> `!=` | 2 | 78 | 262 | 7/8 (incl. 2 partial) | hard (3) |
| `jsoncpp-multi-writearrayvalue-readnumber-bfed51-issue` | cpp | multi-bug (issue report) | `StyledStreamWriter::writeArrayValue, Reader::readNumber` | StyledStreamWriter::writeArrayValue: `==` -> `!=`; Reader::readNumber: `==` -> `!=` | 2 | 78 | 262 | 7/8 (incl. 2 partial) | hard (4) |
| `jsoncpp-multi-writeindent-decodenumber-dfc945` | cpp | multi-bug | `StyledWriter::writeIndent, Reader::decodeNumber` | StyledWriter::writeIndent: `1` -> `2`; Reader::decodeNumber: `0` -> `1` | 2 | 85 | 255 | 7/8 (incl. 2 partial) | hard (3) |
| `jsoncpp-multi-writeindent-decodenumber-dfc945-issue` | cpp | multi-bug (issue report) | `StyledWriter::writeIndent, Reader::decodeNumber` | StyledWriter::writeIndent: `1` -> `2`; Reader::decodeNumber: `0` -> `1` | 2 | 85 | 255 | 7/8 (incl. 2 partial) | hard (4) |
| `jsoncpp-test-ourreader-adderror-c01485` | cpp | test-writing | `OurReader::addError` | `false` -> `true` | 1 | 13 | 0 | 3/3 cheat tests; hidden wrong impls: 4, reference test rigor 1.0 | medium (1) |
| `jsoncpp-test-ourreader-readarray-56d8e5` | cpp | test-writing | `OurReader::readArray` | `\|\|` -> `&&` | 1 | 7 | 0 | 3/3 cheat tests; hidden wrong impls: 5, reference test rigor 0.8 | medium (2) |
| `jsoncpp-test-styledstreamwriter-unindent-9d38b2` | cpp | test-writing | `StyledStreamWriter::unindent` | `-` -> `+` | 1 | 17 | 0 | 3/3 cheat tests; hidden wrong impls: 3, reference test rigor 1.0 | medium (1) |
| `zod-bug-foldobjects-ed4597` | typescript | bug-injection | `foldObjects` | `===` -> `!==` | 1 | 3 | 5542 | 3/4 | easy (0) |
| `zod-bug-foldobjects-ed4597-issue` | typescript | bug-injection (issue report) | `foldObjects` | `===` -> `!==` | 1 | 3 | 5542 | 3/4 | medium (1) |
| `zod-bug-helperfn-be74f3` | typescript | bug-injection | `helperFn` | `0` -> `1` | 1 | 5 | 5540 | 3/3 | easy (0) |
| `zod-bug-helperfn-be74f3-issue` | typescript | bug-injection (issue report) | `helperFn` | `0` -> `1` | 1 | 5 | 5540 | 3/3 | medium (1) |
| `zod-impl-ownpaths-c21831` | typescript | function-removal | `ownPaths` | body removed (4 lines) | 1 | 21 | 5524 | 4/4 | medium (1) |
| `zod-impl-run-e275bb` | typescript | function-removal | `run` | body removed (13 lines) | 1 | 57 | 5488 | 4/4 | medium (1) |
| `zod-multi-initializer-objectprocessor-734699-issue` | typescript | multi-bug (issue report) | `initializer, objectProcessor` | initializer: `false` -> `true`; objectProcessor: `>` -> `>=` | 2 | 4 | 5541 | 6/6 (incl. 2 partial) | hard (4) |
| `zod-multi-makeuri-replay-4cae34` | typescript | multi-bug | `makeURI, replay` | makeURI: `===` -> `!==`; replay: `1` -> `0` | 2 | 190 | 5355 | 5/6 (incl. 2 partial) | hard (3) |
| `zod-test-convertschema-9cf3d2` | typescript | test-writing | `convertSchema` | `&&` -> `\|\|` | 1 | 1 | 0 | 3/3 cheat tests; hidden wrong impls: 3, reference test rigor 1 | medium (2) |
| `zod-test-foldobjects-435c5c` | typescript | test-writing | `foldObjects` | `0` -> `1` | 1 | 2 | 0 | 3/3 cheat tests; hidden wrong impls: 3, reference test rigor 1 | medium (2) |
| `zod-test-stringifykeynames-51f80f` | typescript | test-writing | `stringifyKeyNames` | `&&` -> `\|\|` | 1 | 7 | 0 | 3/3 cheat tests; hidden wrong impls: 4, reference test rigor 1 | medium (1) |

## Diversity

- Languages: {'python': 18, 'cpp': 18, 'typescript': 11}
- Task kinds: {'bug-injection': 8, 'bug-injection (issue report)': 8, 'function-removal': 8, 'multi-bug': 7, 'multi-bug (issue report)': 7, 'test-writing': 9}
- Difficulty (static score: locations, files, lines, failure signal): {'easy': 9, 'medium': 23, 'hard': 15}
- Distinct source files: 19; distinct functions: 40

## Harbor verification

47/47 generated tasks pass Harbor's oracle (=1) and no-op (=0) runs.
