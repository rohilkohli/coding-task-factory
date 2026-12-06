# Demo video script (about 4 minutes)

Two ways to record:

- **A. Live terminal demo.** Needs Docker and Harbor (`uv tool install harbor`).
  It is the strongest version.
- **B. No-setup demo.** A screen recording of the GitHub pages and the deck.
  Use it if Docker is not available. The narration is the same.

## Before recording (option A)

Run these once, so nothing slow happens on camera: Docker images get built
and test results get cached.

```bash
git clone https://github.com/rohilkohli/coding-task-factory.git
```

```bash
cd coding-task-factory
```

```bash
python3 factory/generate.py --repo click --strategy bug-injection --count 3 --seed 1 --out "$PWD/.demo-out"
```

```bash
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a oracle -e docker
```

```bash
harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a nop -e docker
```

```bash
python3 factory/redteam.py tasks/generated/click/click-bug-usageerror-show-eecb2f --out /tmp/redteam-demo.json
```

Use a large terminal font (18 pt or more), and clear the screen between scenes.

## Scenes

| # | Time | Show on screen | Say (simple narration) |
|---|---|---|---|
| 1 | 0:00–0:20 | Deck slide 1, then the README "At a glance" section | "AI coding assistants need coding challenges that are realistic, correct and impossible to cheat. Writing them by hand is slow. We built a factory that makes them automatically from real code." |
| 2 | 0:20–1:05 | Deck slides 3, 4 and 5 (the problem, then who it helps, sector by sector) | "The problem: AI companies, and every business that buys AI coding tools, need coding tasks that are real, correct, fresh and cheat-proof. Today experts write them by hand, public tasks leak into training data, and agents learn to cheat weak graders. This helps AI labs, AI training-data companies, enterprises in banking, telecom, manufacturing, healthcare IT and government, AI tool makers and software-quality teams. Green marks what this prototype has proven; orange marks next steps." |
| 3 | 1:05–1:30 | Deck slide 8 (process flow) | "Point the factory at a repository and a seed. It finds code, changes it, for example by planting a bug, checks the change with the project's own tests, attacks it with wrong answers, and keeps only tasks that pass every gate." |
| 4 | 1:30–2:00 | Run: `python3 factory/generate.py --repo click --strategy bug-injection --count 3 --seed 1 --out "$PWD/.demo-out"` | "Here it generates three bug-fix tasks from click. Every candidate it rejects is logged with the reason. The same seed always gives byte-identical tasks." |
| 5 | 2:00–2:25 | Run: `sed -n '/^## Problem 3/,/^### What I expected/p' tasks/generated/click/click-multi-init-eta-format-message-dc9e6a-issue/instruction.md` | "This is what a solver receives: a real bug report written from actual error output. It shows the expected message, 'Missing option', and what actually happens, 'Missing None'. No AI model wrote it." |
| 6 | 2:25–3:00 | Run: `harbor run -p tasks/generated/click/click-bug-usageerror-show-eecb2f -a oracle -e docker`, then the same with `-a nop` | "In Harbor, the reference answer scores 1 and doing nothing scores 0. Grading happens in a separate sandbox that only receives the solver's code." |
| 7 | 3:00–3:30 | Run: `python3 factory/redteam.py tasks/generated/click/click-bug-usageerror-show-eecb2f --out /tmp/redteam-demo.json` | "AI agents have been caught cheating graders. So we attack our own graders: quit early, patch the test framework, rewrite the tests, forge the results. Before hardening, 11 of 25 tricks worked. Now 175 of 175 score 0." |
| 8 | 3:30–3:50 | Open `validation/MATRIX.md` and `RIGOR.md` on GitHub | "Every task is proven three ways: the original code passes, the given code fails, and the reference passes again, while plausible wrong answers fail. A 16-check certificate covers all 50 tasks." |
| 9 | 3:50–4:05 | Deck slide 2 (number cards) | "50 tasks, 5 kinds, 3 languages: Python, TypeScript and C++. All of it is repeatable with one command. Thank you." |

## Option B (no setup)

Use the same narration, and show these instead of the terminal:

| Scene | Show instead |
|---|---|
| 4 | `tasks/generated/REPORT.md` on GitHub (the funnel table) |
| 5 | One task's `instruction.md` on GitHub |
| 6 | `validation/MATRIX.md` (columns ③ and "Do-nothing agent") |
| 7 | The "Red team" section of `RIGOR.md` |

## Upload

Upload the video to YouTube (as **Unlisted**) or Google Drive (set to
"Anyone with the link"). Check that the link opens in a private browser
window before submitting.
