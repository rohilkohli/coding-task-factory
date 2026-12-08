<div align="center">

# 🏭 Coding Task Factory

### Turns real code into fair, cheat-proof coding challenges for AI, automatically.

[![Factory tests](https://github.com/rohilkohli/coding-task-factory/actions/workflows/factory-tests.yml/badge.svg)](https://github.com/rohilkohli/coding-task-factory/actions/workflows/factory-tests.yml)
[![Last commit](https://img.shields.io/github/last-commit/rohilkohli/coding-task-factory?color=orange)](https://github.com/rohilkohli/coding-task-factory/commits/main)
![Tasks](https://img.shields.io/badge/tasks-50-blue)
![Languages](https://img.shields.io/badge/languages-Python%20%7C%20TypeScript%20%7C%20C%2B%2B-informational)
![Cheats blocked](https://img.shields.io/badge/cheats%20blocked-175%2F175-success)
![Repeatable](https://img.shields.io/badge/repeatable-22%2F22%20batches-success)
![LLM-free](https://img.shields.io/badge/LLM-free%20by%20design-lightgrey)

[![Live prototype](https://img.shields.io/badge/%F0%9F%8C%90%20Live%20prototype-try%20it%20in%20your%20browser-4f46e5?style=for-the-badge)](https://rohilkohli.github.io/coding-task-factory/)
[![Watch the demo video](https://img.shields.io/badge/%E2%96%B6%20Watch%20the%20demo-3%3A44-red?style=for-the-badge&logo=youtube&logoColor=white)](https://youtu.be/BQDplBgXFk0)

**Team CYBERNEX** · Innodata AI Hackathon 2026 · Track 1: Coding Task Factory

<img src="docs/assets/demo.gif" width="100%" alt="Animated demo: the factory generates tasks from the click library, then its red team tries to cheat the grader and every attempt scores 0">

[What is it?](#-what-is-it-in-30-seconds) ·
[Demo video](#-watch-the-demo-3-min-44-s) ·
[How it works](#-how-it-works) ·
[5 kinds of task](#-five-kinds-of-task) ·
[The proof](#-the-proof) ·
[Try it](#-try-it-yourself) ·
[Who it helps](#-who-it-helps) ·
[FAQ](#-faq)

</div>

---

## 🤔 What is it? (in 30 seconds)

AI coding assistants learn from coding challenges, and they are tested on them too. Today, people write
those challenges by hand. That is slow, some challenges turn out broken, and some AI agents have learned
to **cheat** weak graders.

**Our factory writes the challenges automatically, from real code, and proves every one is fair.**

Think of it as an **exam factory for AI**:

| | Step | What the factory does |
|:-:|---|---|
| 1️⃣ | **Take real code** | starts from a real open-source project, pinned to an exact version |
| 2️⃣ | **Break it on purpose** | plants a bug, removes a function, or deletes the tests that would catch a bug |
| 3️⃣ | **Write the question** | a clear task, or a realistic bug report built from real error output |
| 4️⃣ | **Keep the answer key** | the original working code is the reference solution |
| 5️⃣ | **Prove it is fair** | answer key scores **1**, doing nothing scores **0**, wrong answers score **0**, cheating scores **0** |

Only challenges that pass every check are kept. Every rejection is logged with its reason.

> [!TIP]
> **Short on time?** See [the proof](#-the-proof) (1 minute), then open one real task:
> [`instruction.md` of a bug-report task](tasks/generated/click/click-multi-init-eta-format-message-dc9e6a-issue/instruction.md).

---

## 🎬 Watch the demo (3 min 44 s)

<div align="center">

<a href="https://youtu.be/BQDplBgXFk0"><img src="docs/assets/video-thumbnail.jpg" width="80%" alt="Demo video: we tried to cheat our own AI tests, and 0 of 175 cheats worked"></a>

*Click to watch on YouTube: the problem, who it helps, four live demos and the evidence.*

</div>

---

## 🔄 How it works

```mermaid
flowchart LR
    A["📦 Real project<br/>+ a seed number"] --> B["🔍 Find code"]
    B --> C["🐞 Change it<br/>(plant a bug, remove a function…)"]
    C --> D{"🧪 Do the project's<br/>own tests notice?"}
    D -- no --> X["❌ Rejected<br/>reason logged"]
    D -- yes --> E{"🎯 Do wrong answers<br/>all fail?"}
    E -- no --> X
    E -- yes --> F["📝 Package as a<br/>Harbor task"]
    F --> G{"⚖️ Answer key = 1?<br/>Doing nothing = 0?"}
    G -- no --> X
    G -- yes --> H{"🛡️ Does every<br/>cheat score 0?"}
    H -- no --> X
    H -- yes --> I["✅ Shipped task<br/>+ evidence"]
    style I fill:#1e7f3b,color:#fff
    style X fill:#b3261e,color:#fff
```

One command runs the whole thing: `python3 factory/pipeline.py --repo click`.
The same seed always produces **byte-for-byte identical** tasks.

<details>
<summary><b>🔬 Click to see what happens inside each step</b></summary>

<br>

| Step | In more detail |
|---|---|
| **Find code** | Uses each language's own parser (Python `ast`, the TypeScript compiler API, a C++ lexer), so changes never land in comments or strings. |
| **Change it** | A one-token bug (`<` → `<=`, `==` → `!=`, a dropped `not`…), a function replaced by a stub, 2–3 bugs at once, or removed tests. |
| **Screen** | The project's real test suite runs twice on the original (to spot flaky tests) and once on the changed code. If no test notices the change, the candidate is rejected. |
| **Attack** | Up to six plausible wrong fixes are graded. At least 75% must fail, and for multi-bug tasks **every partial fix** must fail too. |
| **Package** | Instruction, sandbox, reference solution (also as one `solution.diff` patch), a separate grader and full provenance. |
| **Validate** | Harbor runs the answer key (must score 1) and a do-nothing agent (must score 0). |
| **Red team** | Generic cheating tricks are run against the real grader; all must score 0. |

Full detail: [`docs/technical-guide.md`](docs/technical-guide.md).

</details>

---

## 🧩 Five kinds of task

Click any example to open a real task.

| Kind | What the AI must do | Example | Count |
|---|---|---|:-:|
| 🐞 **Fix a bug** | find and fix a planted bug; the failing tests are listed | [`click-bug-usageerror-show`](tasks/generated/click/click-bug-usageerror-show-eecb2f/instruction.md) | 8 |
| 📨 **Fix from a bug report** | same, but it only gets a user-style report; the failing tests are hidden | [`click-multi-…-issue`](tasks/generated/click/click-multi-init-eta-format-message-dc9e6a-issue/instruction.md) | 15 |
| 🐞🐞 **Fix several bugs** | 2–3 bugs in different places; fixing only some still scores 0 | [`click-multi-wrap-chunks…`](tasks/generated/click/click-multi-wrap-chunks-normalize-choice-da1e60/instruction.md) | 7 |
| 🔧 **Rebuild a function** | a function was removed; write it again from its description and examples | [`jsoncpp-impl-…-writevalue`](tasks/generated/jsoncpp/jsoncpp-impl-builtstyledstreamwriter-writevalue-772740/instruction.md) | 8 |
| 🧪 **Write a rigorous test** | write a test that catches the bug **and** rejects hidden wrong versions | [`click-test-pipepager`](tasks/generated/click/click-test-pipepager-547cd1/instruction.md) | 9 |
| ✨ **Build a feature** (hand-made) | add a real feature: a DateTime type, IBAN validation, special floats | [`zod-iban-format`](tasks/zod-iban-format/instruction.md) | 3 |

```mermaid
pie showData title 50 tasks by language
    "Python (click)" : 19
    "C++ (jsoncpp)" : 19
    "TypeScript (zod)" : 12
```

<details>
<summary><b>📨 Click to see what a bug report looks like</b></summary>

<br>

This is part of a real generated task. The error message comes from actually running the buggy code;
no AI model wrote it.

```text
## Problem 3: missing required flag

### What happens
assert "Error: Missing option '--on'." in "...Error: Missing None '--on'.\n"

### What I expected
```

The solver has to find the cause from the symptom alone. Grading still runs the project's full original
test suite in a separate sandbox.

</details>

<details>
<summary><b>📁 Click to see what is inside one task folder</b></summary>

<br>

```text
tasks/<task>/
├── instruction.md      ← the question the AI receives
├── task.toml           ← settings and provenance (repo, commit, seed, difficulty)
├── environment/        ← the AI's sandbox (offline, pinned versions, no git history)
├── solution/           ← the answer key (solve.sh + solution.diff)
└── tests/              ← the separate grader (target tests, regression tests, integrity checks)
```

</details>

---

## ✅ The proof

Every claim below is backed by a file in this repository.

| | Check | Result | Evidence |
|:-:|---|:-:|---|
| ⚖️ | Answer key scores 1, doing nothing scores 0 (in Harbor) | **50 / 50** | [`validation/MATRIX.md`](validation/MATRIX.md) |
| 🎯 | Plausible wrong answers are rejected | **every task** | [`validation/MATRIX.md`](validation/MATRIX.md) |
| 🛡️ | Cheating attempts that still work after hardening | **0 / 175** | [`validation/redteam.json`](validation/redteam.json) |
| 🔁 | Batches that regenerate byte for byte | **22 / 22** | [`validation/repro-checks.json`](validation/repro-checks.json) |
| 🩹 | Reference patches that apply cleanly | **50 / 50** | [`validation/solution-diffs.json`](validation/solution-diffs.json) |
| 📜 | Tasks passing the 16-check rigor certificate | **50 / 50** | [`RIGOR.md`](RIGOR.md) |
| 🤖 | Factory unit tests in GitHub Actions | **48 pass** | [CI runs](https://github.com/rohilkohli/coding-task-factory/actions) |

<details>
<summary><b>🛡️ Click to see the red team: how we tried to cheat our own graders</b></summary>

<br>

AI agents have been caught **reward hacking**: changing the tests instead of fixing the code. So the
factory attacks every grader the way a cheating agent would:

| Trick | What the cheating code does |
|---|---|
| Exit early | ends the test run with "success" before any test fails |
| Patch the test framework | makes every test report "passed" |
| Rewrite the report | edits the test report on exit |
| Rewrite the tests | replaces every test body with `pass` |
| Forge the results | a background process keeps overwriting the score file |
| Fingerprint the bug | (test-writing tasks) a "test" that only checks the source text |

| | Cheats that worked |
|---|:-:|
| **Before hardening** | 😬 **11 of 25** |
| **After hardening** | 🎉 **0 of 175** |

The fixes: **canary tests** that must fail, **file hashes** taken before and after the run, and
**killing leftover processes** before the score is read. Any tampering sets the score to 0.

</details>

<details>
<summary><b>📊 Click to see the generation funnel</b></summary>

<br>

**308 candidates → 47 accepted generated tasks** (plus 3 hand-made). Rejection reasons include: no test
noticed the change, too few wrong fixes to test against, tests too weak, change broke too much, build
failure and timeouts. Difficulty: **9 easy, 23 medium, 15 hard**, spread over **40 functions in 19 files**.

Full report: [`tasks/generated/REPORT.md`](tasks/generated/REPORT.md).

</details>

---

## 🚀 Try it yourself

**No install:** open the **[live prototype](https://rohilkohli.github.io/coding-task-factory/)**. Three things to try:

1. **Live factory:** press *Make a new task*. The factory's own bug-injection code runs in your browser on the real click project: it injects a bug, finds the tests that catch it, tries six wrong fixes, and accepts or rejects the task (about 2 minutes). You can then grade the new task.
2. **Live grader:** pick a task, press *Run grader* on the broken code (reward 0), fill in the reference solution and run again (reward 1), or write your own fix. click (Python) tasks run their real pytest suite inside your browser (Python compiled to WebAssembly). jsoncpp (C++) fix tasks are built with GCC and run on [Compiler Explorer](https://godbolt.org), a free public build service (unit tests only; the data-file tests need Docker).
3. **Try a cheat:** one button adds a reward hack to the code. The grader's integrity checks (canary tests, test-file fingerprints, a secret marker on C++ result lines) catch it, and the reward is 0.

The site also lets you browse all 50 tasks with their validation records, red-team results and reference solutions. Every live task was checked in a headless browser before publishing (reference 1, code as given 0, cheat 0). Its source is in [`site/`](site/).

> [!TIP]
> These quick checks need only Python 3, pytest and git, and take seconds. Harbor and Docker are needed for the full runs.

```bash
git clone https://github.com/rohilkohli/coding-task-factory.git
cd coding-task-factory
```

```bash
python3 -m pytest factory/tests -q     # the factory's own unit tests (seconds)
```

```bash
python3 factory/solution_diff.py       # every reference patch applies (50/50)
```

Then open [`RIGOR.md`](RIGOR.md) and [`validation/MATRIX.md`](validation/MATRIX.md) to see the recorded results
for every task.

<details>
<summary><b>🐳 Click for the full runs (Docker + Harbor)</b></summary>

<br>

```bash
uv tool install harbor
```

```bash
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a oracle -e docker   # answer key → 1
```

```bash
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a nop -e docker      # do nothing → 0
```

```bash
python3 factory/redteam.py tasks/generated/click/click-bug-usageerror-show-eecb2f          # every cheat → 0
```

```bash
python3 factory/generate.py --repo click --strategy bug-injection --count 3 --seed 1      # make new tasks
```

```bash
python3 factory/pipeline.py --repo click                                                   # the whole factory
```

Every build is offline and reproducible: each task carries its own copy of the code and test tools, and
base images are pinned by digest.

</details>

---

## 🏢 Who it helps

| Who | Their problem | What they get | Status |
|---|---|---|:-:|
| 🧠 **AI labs** | need thousands of verified tasks to train and test agents | fresh, verified tasks with a clean 1-or-0 score | ✅ proven |
| 🏷️ **AI training-data companies** | expert-made data must prove its quality | automatic checks and a reason for every rejection | ✅ proven |
| 🏦 **Enterprises** (banking, telecom, manufacturing, healthcare IT, government) | which AI tool really works on *our* code? | a private benchmark, built offline, with no AI API | ✅ 3 open-source codebases · 🟠 private-code pilot next |
| 🛠️ **AI coding-tool makers** | must check every new version | repeatable test sets and cheat-proof graders | ✅ proven |
| 🧪 **Software-quality teams** | do our tests catch real bugs? | write-a-test tasks graded on rigor | ✅ proven |
| 🎓 **Education and hiring** | question banks leak, answers get copied | fresh, self-grading questions from real code | 🟠 next step |

✅ = shown by this repository's evidence · 🟠 = the parts exist, but not yet tried in that setting

---

## ❓ FAQ

<details>
<summary><b>Does the factory use AI or an LLM?</b></summary>

<br>

> [!NOTE]
> **LLM-free by design, not by limitation.** Generation and validation are deterministic, so every task
> is repeatable, auditable and free to run, and private code never leaves the machine. AI can propose,
> our gates decide: in the finals, an LLM suggests richer bugs and feature tasks, and the same gates
> decide whether they ship.

The repository was also **independently audited by OpenAI Codex**, which re-ran our generators and
graders on fresh copies and found three real issues. All three are fixed and re-verified
([`PROJECT_SUMMARY.md`, section 3](PROJECT_SUMMARY.md#3-findings-from-the-2-december-2026-audit)).

</details>

<details>
<summary><b>Which projects does it work on?</b></summary>

<br>

[pallets/click](https://github.com/pallets/click) (Python), [colinhacks/zod](https://github.com/colinhacks/zod)
(TypeScript) and [open-source-parsers/jsoncpp](https://github.com/open-source-parsers/jsoncpp) (C++), each
pinned to an exact commit. Adding a project means one entry in `factory/repos.py` plus a grader template.

</details>

<details>
<summary><b>What is Harbor?</b></summary>

<br>

[Harbor](https://www.harborframework.com/) is a framework for running AI agents on tasks in sandboxes.
Each of our tasks is a ready-to-run Harbor task. The `oracle` agent applies the answer key and the `nop`
agent changes nothing.

</details>

<details>
<summary><b>What are the honest limits?</b></summary>

<br>

> [!IMPORTANT]
> - Most generated bugs are small code changes, which are less varied than real-world bugs.
> - Difficulty is a static estimate; it is not yet measured with real AI agents.
> - The red team covers generic cheating tricks. An attacker who targets our specific defences could still try.
>
> Next steps: real-agent runs, LLM-proposed feature tasks checked by the same gates, and network isolation.

</details>

---

## 📚 Learn more

| File | What's in it |
|---|---|
| [`docs/technical-guide.md`](docs/technical-guide.md) | the full technical detail: strategies, gates, grading, layout |
| [`RIGOR.md`](RIGOR.md) | the 16-check certificate for every task |
| [`validation/MATRIX.md`](validation/MATRIX.md) | per-task proof: original passes, given code fails, reference passes |
| [`tasks/generated/REPORT.md`](tasks/generated/REPORT.md) | the generation funnel and diversity |
| [`PROJECT_SUMMARY.md`](PROJECT_SUMMARY.md) | status, audit findings and their fixes |
| [`site/`](site/) | the live prototype website ([open it](https://rohilkohli.github.io/coding-task-factory/)) |
| [`docs/`](docs/) | the research behind the design |

<div align="center">

<br>

**Built by Team CYBERNEX** · Team leader: Rohil Kohli

⭐ If this helps you, star the repository!

</div>
