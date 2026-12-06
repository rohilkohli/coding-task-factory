# Submission form text

Copy these into the hackathon submission form.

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
and passes a 16-check rigor certificate. It needs no LLM to generate or
validate tasks.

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

Python, TypeScript / Node.js, C++17, Docker (offline, digest-pinned builds),
Harbor task framework, pytest, vitest, the TypeScript compiler API, Python
`ast`, GitHub Actions.

## Links

| Field | Value |
|---|---|
| GitHub repository (public) | https://github.com/rohilkohli/coding-task-factory |
| Demo video | *(paste the YouTube or Drive link after uploading)* |
| Deck | *(upload `Coding-Task-Factory-Deck.pptx`, made from the organisers' template)* |

## Short descriptions, if the form asks for them

- **Repository:** source code, the 50 task packages, validation evidence
  (`validation/MATRIX.md`, `RIGOR.md`) and a one-command pipeline
  (`factory/pipeline.py`).
- **Video:** a 4-minute walkthrough with on-screen captions. It covers the problem, the sectors it
  helps, generating tasks, a real bug
  report, Harbor scoring (reference 1, untouched 0), the red team and the
  validation evidence.
- **Deck:** the idea, the problem, who it helps sector by sector, how it works, the architecture, the results and its
  honest limits, in the organisers' template.
