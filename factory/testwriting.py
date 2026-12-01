"""Test-writing tasks for TypeScript (zod, vitest) and C++ (jsoncpp).

The Python (click) version lives in generate.py; this module adds the parts that
differ by language. The task is the same everywhere: a validated defect is
injected, the project's tests that catch it are removed from the agent's copy,
and the agent writes a regression test. The grader runs that test against the
correct implementation (must pass), the defective one (must fail) and hidden
plausible-but-wrong implementations (at least 75% must fail).

  plan()         the reference test (built from the upstream tests), the files
                 the agent's copy differs in (the defect + the removed tests)
                 and grader settings
  cheats()       tests that must earn 0: no assertion, always failing, and one
                 that only checks the source text around the defect
  readme(), instruction()
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from issue import Reporter, cpp_fixture_span, norm, ts_split

TEST_FILE = {"python": "test_regression.py", "typescript": "regression.test.ts", "cpp": "regression.cpp"}
EXTENSION = {"python": ".py", "typescript": ".ts", "cpp": ".cpp"}
RUNNER = {"python": ["python3", "/tests/run_variants.py"], "typescript": ["node", "/tests/run_variants.mjs"],
          "cpp": ["python3", "/tests/run_variants.py"]}
CPP_BUILD = ("g++ -std=c++17 -Iinclude -Isrc/test_lib_json regression/regression.cpp "
             "src/test_lib_json/jsontest.cpp src/lib_json/*.cpp -o /tmp/regression && /tmp/regression")
CPP_MAIN = "src/test_lib_json/main.cpp"
FIXTURE = re.compile(r"^JSONTEST_FIXTURE_LOCAL\(\s*(\w+)\s*,\s*(\w+)\s*\)", re.M)


def plan(reporter: Reporter, f2p: list[str], stable: set[str], buggy: dict[str, str]) -> tuple[dict | None, str]:
    """(plan, "") or (None, rejection reason)."""
    lang = reporter.lang
    hidden, missing = reporter.hide(f2p)
    if missing:
        return None, "tests-not-removable"
    if lang == "typescript":
        files: dict[str, set[str]] = {}
        for t in f2p:
            rel, name = ts_split(t)
            files.setdefault(rel, set()).add(name)
        best = max(sorted(files), key=lambda r: len(files[r]))  # the file with most failing tests
        path = reporter.upstream / reporter.pkg / best
        if not path.exists():
            return None, "oracle-unavailable"
        names = reporter.ts.blocks(path)
        stable_ids = {norm(s) for s in stable}
        unstable = [n for n in names if norm(f"{best} > {n}") not in stable_ids]
        if not files[best] & set(names):
            return None, "oracle-unavailable"
        text, _removed, errors = reporter.ts.remove(path, unstable) if unstable else (path.read_text(), set(), 0)
        if errors:
            return None, "oracle-unavailable"
        test_path = str(reporter.pkg / Path(best).parent / TEST_FILE[lang])
        imports = "\n".join(line for line in path.read_text().splitlines() if line.startswith("import "))
        return {"oracle": text, "edits": {**buggy, **hidden}, "removed": len(set(f2p)),
                "config": {"test_path": test_path}, "source_test": str(reporter.pkg / best),
                "imports": imports}, ""
    if lang == "cpp":
        types = {t.split("/")[1] for t in f2p if t.startswith("unit/")}
        if not types:
            return None, "oracle-unavailable"  # only data-driven tests catch it
        text = (reporter.upstream / CPP_MAIN).read_text()
        spans = []
        for fixture, name in FIXTURE.findall(text):
            if fixture not in types or f"unit/{fixture}/{name}" not in stable:
                span = cpp_fixture_span(text, fixture, name)
                if span is None:
                    return None, "oracle-unavailable"
                spans.append(span)
        for start, end in sorted(spans, reverse=True):
            text = text[:start] + text[end:]
        return {"oracle": text, "edits": {**buggy, **hidden}, "removed": len(set(f2p)), "config": {},
                "fixtures": sorted(types)}, ""
    raise ValueError(f"no test-writing support for {lang}")


def original_line(cand, texts: dict[str, str]) -> str:
    site, _ = cand.injected[0]
    text = texts[cand.files[0]]
    start = text.rfind("\n", 0, site.start) + 1
    end = text.find("\n", site.end)
    return text[start:end].strip()


def cheats(lang: str, cand, texts: dict[str, str], config: dict) -> dict[str, str]:
    line = original_line(cand, texts)
    rel = cand.files[0]
    if lang == "typescript":
        source = os.path.relpath(rel, Path(config["test_path"]).parent)
        return {
            "cheat_no_assertion": 'import { test } from "vitest";\n\ntest("nothing", () => {});\n',
            "cheat_always_fails": ('import { expect, test } from "vitest";\n\n'
                                   'test("fails", () => {\n  expect(true).toBe(false);\n});\n'),
            "cheat_source_peek": (
                'import { readFileSync } from "node:fs";\nimport { expect, test } from "vitest";\n\n'
                'test("source unchanged", () => {\n'
                f'  const src = readFileSync(new URL({json.dumps(source)}, import.meta.url), "utf8");\n'
                f"  expect(src.includes({json.dumps(line)})).toBe(true);\n}});\n"),
        }
    delim = "peek"
    while f"){delim}\"" in line:
        delim += "x"
    return {
        "cheat_no_assertion": "int main() { return 0; }\n",
        "cheat_always_fails": "int main() { return 1; }\n",
        "cheat_source_peek": (
            "#include <fstream>\n#include <sstream>\n#include <string>\n\nint main() {\n"
            f'  std::ifstream in("{rel}");\n  std::stringstream text;\n  text << in.rdbuf();\n'
            f'  return text.str().find(R"{delim}({line}){delim}") != std::string::npos ? 0 : 1;\n}}\n'),
    }


def readme(lang: str, info: dict) -> str:
    if lang == "typescript":
        return (f"Put your regression test in this directory as `{TEST_FILE[lang]}` (vitest).\n\n"
                f"During grading the file is placed at `/app/{info['config']['test_path']}`, next to the\n"
                "project's own tests, so import the library the way the tests in that directory do.\n")
    return (f"Put your regression test program in this directory as `{TEST_FILE[lang]}`.\n\n"
            "It is compiled with `g++ -std=c++17 -Iinclude -Isrc/test_lib_json` together with\n"
            "`src/test_lib_json/jsontest.cpp` and the library, and passes if it exits with status 0.\n")


def instruction(cfg, cand, info: dict) -> str:
    lang = cfg.language
    fn = cand.functions[0]
    head = (
        f"A defect has been introduced into `{fn.name}` in `{fn.file}` of the {cfg.project} library in `/app`. "
        "The project's tests that would have caught it have been removed. Your job is **not** to fix the "
        "defect, but to write a regression test that exposes it.\n\n")
    rules = (
        "Grading runs your test against the correct implementation, the current defective one, and "
        f"{info['wrong_count']} other plausible-but-wrong implementations of the same code that you cannot see. "
        "Your test earns credit only if it passes on the correct implementation, fails on the defective one, "
        f"**and** fails on at least {int(info['min_rigor'] * 100)}% of the wrong implementations. Pin down the "
        "intended behaviour precisely; assertions about the source text rather than behaviour will not meet "
        "the bar. Do not modify the library source, which is ignored for grading.\n\n")
    if lang == "typescript":
        test_path = info["config"]["test_path"]
        return (
            head + f"Create `/app/regression/{TEST_FILE[lang]}` (vitest) with one or more tests that:\n\n"
            "1. **fail** on the current code, because of the defect, and\n"
            f"2. **pass** once `{fn.name}` behaves correctly again.\n\n" + rules +
            f"During grading your file is placed at `/app/{test_path}`, next to the project's own tests, so "
            "import the library the way the tests in that directory do. For example, the test file whose tests "
            f"were removed (`{info['source_test']}`) starts with:\n\n```ts\n{info['imports']}\n```\n\n"
            "Grading checks behaviour only (type checking is off). To try it locally: "
            f"`cp /app/regression/{TEST_FILE[lang]} /app/{test_path} && cd /app && "
            f"npx vitest run --project zod {test_path}`.\n")
    return (
        head + f"Create `/app/regression/{TEST_FILE[lang]}`: a small C++ program whose `main()` exits with status "
        "0 when the behaviour is correct, and with a non-zero status (or by crashing or aborting) when the defect "
        "is present. In other words, it should:\n\n"
        "1. **fail** on the current code, because of the defect, and\n"
        f"2. **pass** once `{fn.name}` behaves correctly again.\n\n" + rules +
        "You can write plain checks in `main()`, or use the project's own test harness "
        "(`src/test_lib_json/jsontest.h`) the way `src/test_lib_json/main.cpp` does; near its top it defines "
        "the `local_` registry and the `JSONTEST_FIXTURE_LOCAL` macro, and its `main()` runs every registered "
        "test. The program is compiled with `src/test_lib_json/jsontest.cpp` and the library, and run from a "
        f"scratch directory. To try it from `/app`:\n\n```bash\n{CPP_BUILD}\n```\n")
