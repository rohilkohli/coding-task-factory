# Submission form text

Copy these into the hackathon submission form.

## Form-ready versions (the form allows at most 1024 characters per box)

**Prototype Brief** (954 characters):

```text
Coding Task Factory is a reusable pipeline that turns a real codebase into validated coding tasks for AI agents, in Harbor format. One factory works on all three required repositories: click (Python), zod (TypeScript) and jsoncpp (C++). It makes five kinds of task: fix a bug, fix a bug from a user-style bug report built from real failure output, fix several bugs at once, rebuild a function, and write a rigorous regression test. Every task is proven: the original code passes, the code given to the solver fails, the reference solution passes again in Harbor, and plausible wrong answers and partial fixes are rejected. A built-in red team attacks every grader with cheating tricks: 11 of 25 worked before hardening, 0 of 175 after. The release has 50 tasks, rebuilds byte for byte from the same seed (22 of 22 batches) and passes a 16-check rigor certificate. LLM-free by design, and independently audited by OpenAI Codex (3 issues found, all fixed).
```

**Technology Stack being used** (884 characters):

```text
Core: Python 3 (the whole factory: generation, validation, packaging, reporting). Target codebases: Python (click), TypeScript / Node.js (zod), C++17 (jsoncpp). Code understanding: Python ast and tokenize, the TypeScript Compiler API, a custom C++ lexer with brace matching. Execution and isolation: Docker with offline builds, base images pinned by digest, and a separate grader sandbox. Task format and evaluation: Harbor task framework (oracle and no-op agents, harbor lint). Testing: pytest, vitest and jsoncpp's own test harness. Quality and automation: a built-in red team for cheat detection, a 16-check rigor certificate, GitHub Actions CI (48 unit tests). Reproducibility: Git-pinned source commits and seeded generation (same seed = byte-identical tasks). AI: LLM-free by design, so every task is repeatable, auditable and free to run; independently audited by OpenAI Codex.
```

The longer versions below are for reference.

## Challenge

Track 1: Coding Task Factory

## Prototype brief (about 150 words)

Coding Task Factory is a reusable pipeline that turns a real codebase into
validated coding tasks for AI agents, in Harbor format. One factory works on
all three required repositories: click (Python), zod (TypeScript) and jsoncpp
(C++). It produces five kinds of task: fix a bug, fix a bug from a user-style
bug report built from real failure output, fix several bugs at once, rebuild a
function, and write a rigorous regression test.

Every task is proven three ways: the original code passes its target tests,
the code given to the solver fails them, and the reference solution passes
again in Harbor, while plausible wrong answers and partial fixes are rejected.
A built-in red team attacks every grader with generic cheating tricks. Before
hardening, 11 of 25 tricks worked; after hardening, 0 of 175 do. The release
has 50 tasks, regenerates byte for byte from the same seed (22 of 22 batches),
and passes a 16-check rigor certificate. By design, it needs no LLM to
generate or validate tasks. An independent AI audit by OpenAI Codex found
three issues; all are fixed and re-verified.

## Problem and who it helps (if the form has a field for it)

AI coding agents are trained and tested on coding tasks. Today experts write
these by hand, public tasks leak into training data, and agents learn to cheat
weak graders. The factory makes real, verified, cheat-resistant tasks
automatically. It helps AI labs, AI training-data companies, enterprises
choosing AI coding tools (banking, telecom, manufacturing, healthcare IT,
government), AI coding-tool makers and software-quality teams; education and
hiring is a next step. Deck slides 3 to 5 break this down sector by sector,
marking what is proven and what is a next step.

## Technologies used

Copy the text inside the box:

```text
TECHNOLOGY STACK

• Core language
  Python 3 — the whole factory: generation, validation, packaging and reporting

• Target codebases (3 languages)
  Python (click) · TypeScript / Node.js (zod) · C++17 (jsoncpp)

• Code understanding
  Python ast + tokenize · TypeScript Compiler API · custom C++ lexer with brace matching

• Execution & isolation
  Docker — offline builds, base images pinned by digest, separate grader sandbox

• Task format & evaluation
  Harbor task framework — oracle and no-op agents, harbor lint

• Testing
  pytest · vitest · jsoncpp's own test harness

• Quality & automation
  Built-in red team (cheat detection) · 16-check rigor certificate · GitHub Actions CI (48 unit tests)

• Reproducibility
  Git-pinned source commits · seeded generation (same seed = byte-identical tasks)

• AI: LLM-free by design, not by limitation
  Generation and validation are deterministic, so every task is repeatable, auditable and free
  to run, and private code never leaves the machine. AI can propose, our gates decide: in the
  finals, an LLM suggests richer bugs and feature tasks, and the same gates decide whether
  they ship.

• Independent AI audit: OpenAI Codex
  Re-ran our generators and graders on fresh copies and found 3 real issues: a correct test
  scoring 0 on a clean checkout, a C++ task accepting a wrong answer, and release checks
  passing on incomplete evidence. All 3 are fixed and re-verified (PROJECT_SUMMARY.md, section 3).
```

Short version, if the field is small:

```text
Python 3 · TypeScript/Node.js · C++17 · Docker (offline, digest-pinned) · Harbor · pytest · vitest · Python ast · TypeScript Compiler API · GitHub Actions · LLM-free by design · independently audited by OpenAI Codex
```

## Use of AI tools (if the form asks)

The factory needs no LLM to generate or validate tasks. OpenAI Codex
independently audited the repository: it re-ran generators and graders on
fresh copies, and the three issues it found are fixed. AI coding assistants
were also used during development; every result in the repository is backed
by recorded test runs.

## Links

| Field | Value |
|---|---|
| GitHub repository (public) | https://github.com/rohilkohli/coding-task-factory |
| Demo video | https://youtu.be/BQDplBgXFk0 |
| Deck | *(upload `Coding-Task-Factory-Deck.pptx`, made from the organisers' template)* |

## Short descriptions, if the form asks for them

- **Repository:** source code, the 50 task packages, validation evidence
  (`validation/MATRIX.md`, `RIGOR.md`) and a one-command pipeline
  (`factory/pipeline.py`).
- **Video:** a 3 min 44 s walkthrough with voice-over and subtitles. It covers the problem, the sectors it
  helps, generating tasks, a real bug
  report, Harbor scoring (reference 1, untouched 0), the red team and the
  validation evidence.
- **Deck:** the idea, the problem, who it helps sector by sector, how it works, the architecture, the results and its
  honest limits, in the organisers' template.
