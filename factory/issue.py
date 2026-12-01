"""Issue-report tasks: the solver gets a user's bug report, not a list of failing tests.

For a validated bug (or multi-bug group) the factory:

1. runs the repository's own grader once on the buggy code and keeps its logs
   (generate.grader_logs);
2. picks, for each defect, a failing test that makes a short reproduction and
   whose failure message is informative;
3. writes a bug report from that real evidence: how to reproduce (the test's
   code, or for jsoncpp data tests the input document), what happens (the
   cleaned failure message) and what was expected;
4. removes every fail-to-pass test from the solver's copy of the repository, as
   if the bug had slipped through untested. Grading is unchanged: it runs the
   full pristine test suite in its own sandbox;
5. rejects a report that quotes a changed source line (that would give the fix
   away) or names a changed source file.

No language model is involved: every sentence is a template filled from
evidence, so the same seed always gives the same report.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import tempfile
import textwrap
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from codeops import drop_functions, test_function, test_module_path

FACTORY = Path(__file__).resolve().parent
ADDRESS = re.compile(r"\b0x[0-9a-fA-F]{6,}\b")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
MAX_OBSERVED_LINES = 14
MAX_REPRO_LINES = 45


def norm(s: str) -> str:
    return " ".join(s.split())


@dataclass
class Symptom:
    test: str
    title: str
    lang: str            # code-fence language of the reproduction
    repro_intro: str
    repro: str
    observed: str
    expected: str


# ----------------------------------------------------------------------------
# Failure messages from the grader's logs

def failures(language: str, logs: Path) -> dict[str, str]:
    """{test id: raw failure text} for the failing tests of one grader run."""
    out: dict[str, str] = {}
    if language == "python" and (logs / "junit.xml").exists():
        for case in ET.parse(logs / "junit.xml").getroot().iter("testcase"):
            for child in case:
                if child.tag in ("failure", "error"):
                    out[f"{case.get('classname') or 'hidden'}::{case.get('name')}"] = child.text or ""
    elif language == "typescript" and (logs / "vitest.json").exists():
        for result in json.loads((logs / "vitest.json").read_text()).get("testResults", []):
            rel = result["name"].split("/packages/zod/", 1)[-1]
            for a in result.get("assertionResults", []):
                if a.get("status") == "failed" and a.get("failureMessages"):
                    out[norm(f"{rel} > {a['fullName']}")] = a["failureMessages"][0]
    elif language == "cpp":
        if (logs / "unit_failures.json").exists():
            out.update(json.loads((logs / "unit_failures.json").read_text()))
        if (logs / "data_tests.log").exists():
            for section in (logs / "data_tests.log").read_text().split("### ")[1:]:
                writer, _, body = section.partition("\n")
                details = body.split("--- stderr ---", 1)[0].split("Failure details:", 1)
                if len(details) < 2:
                    continue
                for block in re.split(r"\n(?=\* Test )", details[1]):
                    m = re.match(r"\s*\* Test \S*/(\S+\.json)\n(.*)", block, re.S)
                    if m:
                        out[f"data/{m.group(1)} [{writer.strip()}]"] = m.group(2)
    return out


def clean(language: str, raw: str) -> str:
    """The informative part of a failure message: no stack frames, library source
    lines, file paths or memory addresses."""
    text = ANSI.sub("", raw)
    if language == "python":  # pytest marks the explanation lines with "E"
        lines = textwrap.dedent("\n".join(l[1:] for l in text.splitlines() if l.startswith("E"))).splitlines()
    elif language == "typescript":
        lines = []
        for line in text.splitlines():
            if re.match(r"^\s+at ", line):
                break
            lines.append(line)
    else:
        lines = [re.sub(r"^\s*\S*main\.cpp\(\d+\):\s*", "", l) for l in text.splitlines()
                 if not l.startswith("Testing ") and l.strip()]
        lines = textwrap.dedent("\n".join(lines)).splitlines()
    out = []
    for line in lines:
        line = ADDRESS.sub("0x...", line.rstrip())
        out.append(line if len(line) <= 200 else line[:197] + "...")
    while out and not out[-1].strip():
        out.pop()
    if language == "cpp" and out and out[-1].endswith(":"):  # e.g. a bare "Parsing failed:"
        out[-1] = out[-1][:-1]
    if len(out) > MAX_OBSERVED_LINES:
        out = out[:MAX_OBSERVED_LINES] + ["..."]
    return "\n".join(out).strip("\n")


# ----------------------------------------------------------------------------
# Reproductions

def cpp_block_end(text: str, i: int) -> int:
    """Index of the brace matching text[i] == '{', skipping comments and literals."""
    depth, n = 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            i = text.find("\n", i)
            i = n if i < 0 else i
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                return -1
            i = j + 1
        elif c == "R" and text.startswith('R"', i):
            m = re.match(r'R"([^(\s]*)\(', text[i:])
            if m:
                j = text.find(f'){m.group(1)}"', i)
                if j < 0:
                    return -1
                i = j + len(m.group(1)) + 1
        elif c in "\"'":
            j = i + 1
            while j < n and text[j] != c:
                j += 2 if text[j] == "\\" else 1
            i = j
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def cpp_fixture_span(text: str, fixture: str, name: str) -> tuple[int, int] | None:
    m = re.search(rf"^JSONTEST_FIXTURE_LOCAL\(\s*{re.escape(fixture)}\s*,\s*{re.escape(name)}\s*\)\s*\{{",
                  text, re.M)
    if not m:
        return None
    end = cpp_block_end(text, m.end() - 1)
    return None if end < 0 else (m.start(), end + 1)


class TsTests:
    """vitest test blocks per file (via ts_tests.mjs), cached."""

    def __init__(self, ts_module: Path | None):
        self.ts_module = ts_module
        self._cache: dict[Path, dict[str, str]] = {}

    def blocks(self, path: Path) -> dict[str, str]:
        if path not in self._cache:
            proc = subprocess.run(["node", str(FACTORY / "ts_tests.mjs"), str(self.ts_module), "list", str(path)],
                                  capture_output=True, text=True)
            self._cache[path] = {t["name"]: textwrap.dedent(t["text"]) for t in json.loads(proc.stdout or "[]")}
        return self._cache[path]

    def remove(self, path: Path, names: list[str]) -> tuple[str, set[str], int]:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(sorted(names), fh)
        proc = subprocess.run(["node", str(FACTORY / "ts_tests.mjs"), str(self.ts_module), "remove", str(path),
                               fh.name], capture_output=True, text=True)
        Path(fh.name).unlink()
        res = json.loads(proc.stdout)
        return res["text"], set(res["removed"]), res["errors"]


def ts_split(test_id: str) -> tuple[str, str]:
    """'src/x.test.ts > a b' -> ('src/x.test.ts', 'a b'); also the typecheck form 'f > f name'."""
    rel, _, name = test_id.partition(" > ")
    if name.startswith(rel + " "):
        name = name[len(rel) + 1:]
    return rel, norm(name)


def words(identifier: str) -> str:
    """'writeNestedObjects' / 'write_nested_objects' -> 'write nested objects'."""
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", identifier).replace("_", " ")
    return norm(s).lower()


class Reporter:
    """Builds symptoms and hides tests for one repository."""

    def __init__(self, cfg, upstream: Path, ts_module: Path | None):
        self.cfg, self.upstream = cfg, upstream
        self.lang = cfg.language
        self.ts = TsTests(ts_module)
        # zod's test ids are relative to its package directory
        self.pkg = Path(cfg.artifacts[0]).relative_to("/app").parent if self.lang == "typescript" else Path(".")

    # --- reproductions ------------------------------------------------------

    def symptom(self, test_id: str, raw: str) -> Symptom | None:
        observed = clean(self.lang, raw)
        if not observed:
            return None
        if self.lang == "python":
            return self._python(test_id, raw, observed)
        if self.lang == "typescript":
            return self._typescript(test_id, observed)
        if test_id.startswith("unit/"):
            return self._cpp_unit(test_id, observed)
        if test_id.startswith("data/"):
            return self._cpp_data(test_id, observed)
        return None

    def _python(self, test_id: str, raw: str, observed: str) -> Symptom | None:
        module = test_module_path(test_id)
        path = self.upstream / module
        if not path.exists():
            return None
        text = path.read_text()
        name = test_function(test_id)
        node = next((n for n in ast.parse(text).body
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name), None)
        if node is None:
            return None
        start = min([node.lineno] + [d.lineno for d in node.decorator_list])
        repro = "".join(text.splitlines(keepends=True)[start - 1:node.end_lineno]).rstrip()
        case = ""
        if "[" in test_id:  # parametrized: name the failing case, from pytest's argument listing
            params = parametrize_names(node)
            header = ", ".join(raw.split("\n\n", 1)[0].splitlines())
            found = []
            for p in params:
                m = re.search(rf"(?:^|, ){re.escape(p)} = (.*?)(?=, [A-Za-z_]\w* = |$)", header)
                if m:
                    found.append(f"`{p} = {ADDRESS.sub('0x...', m.group(1))}`")
            if found:
                case = f"\n\nThe failing case is {', '.join(found)}."
        fixtures = " and uses the fixtures in `tests/conftest.py`" if "runner" in repro or "tmp_path" in repro else ""
        return Symptom(
            test_id, words(name.removeprefix("test_")), "python",
            f"Here is a small pytest test that shows the problem (it belongs in `{module}`{fixtures}):",
            repro, observed + "", "The assertions in the test should hold, as they did before." + case)

    def _typescript(self, test_id: str, observed: str) -> Symptom | None:
        rel, name = ts_split(test_id)
        path = self.upstream / self.pkg / rel
        if not path.exists():
            return None
        block = self.ts.blocks(path).get(name)
        if block is None:
            return None
        return Symptom(
            test_id, name, "ts",
            f"Here is a small vitest test that shows the problem (it belongs in `{self.pkg / rel}`, "
            "which defines any helpers it uses):",
            block, observed, "The test should pass, as it did before.")

    def _cpp_unit(self, test_id: str, observed: str) -> Symptom | None:
        fixture, _, name = test_id[len("unit/"):].partition("/")
        main = self.upstream / "src/test_lib_json/main.cpp"
        text = main.read_text()
        span = cpp_fixture_span(text, fixture, name)
        if span is None:
            return None
        return Symptom(
            test_id, f"{fixture.removesuffix('Test')}: {words(name)}", "cpp",
            "Here is a small test case for the project's own test harness "
            "(`src/test_lib_json/main.cpp`) that shows the problem:",
            text[span[0]:span[1]], observed,
            "The `Expected` value above, as before.")

    def _cpp_data(self, test_id: str, observed: str) -> Symptom | None:
        name, _, writer = test_id[len("data/"):].partition(" ")
        writer = writer.strip("[]") or "StyledWriter"
        doc = self.upstream / "test/data" / name
        expected = doc.with_suffix(".expected")
        if not doc.exists() or not expected.exists():
            return None
        exp_lines = expected.read_text().rstrip().splitlines()
        if len(exp_lines) > 25:
            return None
        kind = words(re.sub(r"_\d+\w*$", "", re.sub(r"^(legacy_)?(fail_)?test_", "", Path(name).stem)))
        return Symptom(
            test_id, f"wrong output for a JSON {kind} document ({writer})", "json",
            f"Running `jsontestrunner --json-writer {writer}` on this JSON document gives the wrong result. "
            "(The runner parses the document, prints every value, writes the document back out with the "
            "writer and parses that again, as `test/runjsontests.py` does.)",
            doc.read_text().rstrip(), observed,
            "The runner should print:\n\n```\n" + "\n".join(exp_lines) + "\n```")

    # --- hiding the tests ----------------------------------------------------

    def hide(self, tests: list[str]) -> tuple[dict[str, str | None], list[str]]:
        """Edits that remove these tests from the solver's copy, and the tests that could not be removed."""
        edits: dict[str, str | None] = {}
        missing: list[str] = []
        if self.lang == "python":
            modules: dict[str, set[str]] = {}
            for t in tests:
                if "::" in t and (self.upstream / test_module_path(t)).exists():
                    modules.setdefault(test_module_path(t), set()).add(test_function(t))
                else:
                    missing.append(t)
            for module, names in sorted(modules.items()):
                text = (self.upstream / module).read_text()
                present = {n.name for n in ast.parse(text).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
                missing += [t for t in tests if "::" in t and test_module_path(t) == module
                            and test_function(t) not in present]
                edits[module] = drop_functions(text, names)
        elif self.lang == "typescript":
            files: dict[str, list[str]] = {}
            for t in tests:
                rel, name = ts_split(t)
                files.setdefault(rel, []).append(name)
            for rel, names in sorted(files.items()):
                path = self.upstream / self.pkg / rel
                if not path.exists():
                    missing += [f"{rel} > {n}" for n in names]
                    continue
                text, removed, errors = self.ts.remove(path, names)
                if errors:
                    missing += [f"{rel} > {n}" for n in names]
                    continue
                missing += [f"{rel} > {n}" for n in names if n not in removed]
                edits[str(self.pkg / rel)] = text
        else:
            main_rel = "src/test_lib_json/main.cpp"
            text = (self.upstream / main_rel).read_text()
            spans = []
            for t in sorted(set(tests)):
                if t.startswith("unit/"):
                    fixture, _, name = t[len("unit/"):].partition("/")
                    span = cpp_fixture_span(text, fixture, name)
                    if span is None:
                        missing.append(t)
                    else:
                        end = span[1]
                        while end < len(text) and text[end] == "\n" and end - span[1] < 2:
                            end += 1
                        spans.append((span[0], end))
                elif t.startswith("data/"):
                    name = t[len("data/"):].split(" ", 1)[0]
                    for rel in (f"test/data/{name}", f"test/data/{Path(name).with_suffix('.expected')}"):
                        if (self.upstream / rel).exists():  # fail_* documents have no .expected file
                            edits[rel] = None
                else:
                    missing.append(t)
            if spans:
                for start, end in sorted(set(spans), reverse=True):
                    text = text[:start] + text[end:]
                edits[main_rel] = text
        return edits, missing


def parametrize_names(node: ast.FunctionDef) -> list[str]:
    names: list[str] = []
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "parametrize" and d.args:
            first = d.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                names += [n.strip() for n in first.value.split(",") if n.strip()]
            elif isinstance(first, (ast.Tuple, ast.List)):
                names += [e.value for e in first.elts if isinstance(e, ast.Constant)]
    return names


# ----------------------------------------------------------------------------
# Choosing the reproduction and checking for leaks

def forbidden_strings(cand, texts: dict[str, str], new_files: dict[str, str]) -> list[str]:
    """Text a report must not contain: the changed source lines (before and after),
    and the changed source files (entries "file:<path>")."""
    out = set()
    shift: dict[str, int] = {}  # later edits in the same file move by the earlier edits' length change
    for e in sorted(cand.edits, key=lambda e: (e.file, e.start)):
        delta = shift.get(e.file, 0)
        shift[e.file] = delta + len(e.new) - (e.end - e.start)
        for text, start, end in ((texts[e.file], e.start, e.end),
                                 (new_files[e.file], e.start + delta, e.start + delta + len(e.new))):
            line_start = text.rfind("\n", 0, start) + 1
            line_end = text.find("\n", end)
            for line in text[line_start:None if line_end < 0 else line_end].splitlines():
                if len(line.strip()) >= 12:
                    out.add(line.strip())
        out.add("file:" + e.file)
    return sorted(out)


def mentions_file(text: str, rel: str) -> bool:
    """`rel` (a source path) or its file name as a whole name: `tests/test_core.py` does not mention `core.py`."""
    return rel in text or re.search(rf"(?<![\w/.-]){re.escape(Path(rel).name)}", text) is not None


def leaks(symptom: Symptom, forbidden: list[str]) -> bool:
    body = "\n".join([symptom.title, symptom.repro_intro, symptom.repro, symptom.observed, symptom.expected])
    return any(mentions_file(body, f[5:]) if f.startswith("file:") else f in body for f in forbidden)


def choose(reporter: Reporter, tests: list[str], fails: dict[str, str], forbidden: list[str]) -> Symptom | None:
    """The failing test that makes the best short, non-leaking reproduction."""
    ranked = []
    for t in sorted(set(tests)):
        raw = fails.get(norm(t)) if reporter.lang == "typescript" else fails.get(t)
        if raw is None:
            continue
        s = reporter.symptom(t, raw)
        if s is None or not s.repro.strip() or leaks(s, forbidden):
            continue
        n = len(s.repro.splitlines())
        if n > MAX_REPRO_LINES:
            continue
        ranked.append(((n + len(s.observed.splitlines()), t), s))
    return min(ranked, key=lambda x: x[0])[1] if ranked else None


# ----------------------------------------------------------------------------
# The report

INTROS = [
    "After updating to the latest version of {project} from this repository, something that used to work "
    "no longer does.",
    "I think a recent change broke {project}: the example below used to work and now fails.",
    "Since pulling the latest changes, {project} behaves differently from before in the case below.",
]
MULTI_INTROS = [
    "After updating to the latest version of {project} from this repository, I ran into {n} separate problems. "
    "They look unrelated, so I'm reporting them together.",
    "Several things broke in {project} with the latest changes. I found {n} problems that look independent of "
    "each other.",
]


def pick(options: list[str], key: str) -> str:
    return options[int(hashlib.sha256(key.encode()).hexdigest(), 16) % len(options)]


def section(s: Symptom, heading: str) -> str:
    return (f"{heading} Steps to reproduce\n\n{s.repro_intro}\n\n```{s.lang}\n{s.repro}\n```\n\n"
            f"{heading} What happens\n\n```\n{s.observed}\n```\n\n{heading} What I expected\n\n{s.expected}\n")


def report(cfg, task_id: str, symptoms: list[Symptom]) -> str:
    src_dirs = sorted({str(Path(g).parent) for g in cfg.source_globs})
    where = ", ".join(f"`/app/{d}`" for d in src_dirs)
    if len(symptoms) == 1:
        s = symptoms[0]
        body = (f"# Regression: {s.title}\n\n{pick(INTROS, task_id).format(project=cfg.project)}\n\n"
                + section(s, "##"))
        scope = "Please find the cause in the library source and fix it."
    else:
        body = (f"# {len(symptoms)} regressions after the latest changes\n\n"
                + pick(MULTI_INTROS, task_id).format(project=cfg.project, n=len(symptoms)) + "\n")
        for i, s in enumerate(symptoms, 1):
            body += f"\n## Problem {i}: {s.title}\n\n" + section(s, "###")
        scope = ("These are independent defects in different parts of the library. Please find and fix every "
                 "one of them; fixing only some is not enough.")
    return (body + "\n---\n\n"
            f"The repository in `/app` is the {cfg.project} library (source under {where}). {scope} The project's "
            "tests that cover this behaviour are not included in your copy of the repository. Grading runs the "
            "project's full original test suite, including those tests, and every test that passes now must "
            "still pass. Do not modify the tests.\n\n"
            f"{cfg.test_hint}\n")


def build(reporter: Reporter, cfg, cand, f2p: list[str], adv: dict, texts: dict[str, str],
          new_files: dict[str, str], logs: Path, task_id: str) -> tuple[dict | None, str]:
    """(issue info, "") or (None, rejection reason)."""
    fails = failures(cfg.language, logs)
    forbidden = forbidden_strings(cand, texts, new_files)
    groups = [d["tests"] for d in adv["defects"]] if adv.get("defects") else [f2p]
    symptoms = []
    for tests in groups:
        s = choose(reporter, tests, fails, forbidden)
        if s is None:
            return None, "issue-no-reproduction"
        symptoms.append(s)
    hidden, missing = reporter.hide(f2p)
    if missing:
        return None, "issue-tests-not-removable"
    return {"text": report(cfg, task_id, symptoms), "hidden": hidden,
            "symptom_tests": [s.test for s in symptoms], "hidden_tests": len(set(f2p))}, ""
