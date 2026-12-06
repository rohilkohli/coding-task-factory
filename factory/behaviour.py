"""Extract concise input/output examples from the assertions in a task's target tests."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from codeops import test_function, test_module_path
from issue import Reporter, cpp_fixture_span, ts_split, words


@dataclass(frozen=True)
class Case:
    topic: str
    edge: bool
    text: str
    test: str


def inline(value: str) -> str:
    value = value.replace("\n", r"\n").replace("\r", r"\r").replace("\t", r"\t")
    fence = "`" * (1 + max((len(run) for run in re.findall(r"`+", value)), default=0))
    return f"{fence}{value}{fence}"


def boundary(value: str) -> bool:
    return bool(re.fullmatch(r'''None|null|nullptr|false|False|0[uUlL]*|-\d+(?:\.\d+)?|""|''|\{\s*\}|\[\s*\]''',
                             value.strip()))


@lru_cache(maxsize=64)
def python_tests(path: Path) -> dict:
    return {n.name: n for n in ast.parse(path.read_text()).body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def completion_cases(node, body, test):
    # Other shells share this test body. Match the collected pytest parameter
    # id as well as the assertion before using a row of the table.
    if "assert result.output == expect" not in body:
        return
    commands = []
    for n in ast.walk(node):
        if (isinstance(n, ast.Call) and ast.unparse(n.func) == "Command" and n.args
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
            help_text = next((k.value.value for k in n.keywords if k.arg == "help"
                              and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str)), None)
            commands.append(inline(n.args[0].value) + (f" (help {inline(help_text)})" if help_text else ""))
    for dec in node.decorator_list:
        if not (isinstance(dec, ast.Call) and ast.unparse(dec.func).endswith(".parametrize")
                and len(dec.args) >= 2 and isinstance(dec.args[1], (ast.List, ast.Tuple))):
            continue
        if ast.unparse(dec.args[0]) != "('shell', 'env', 'expect')":
            continue
        for i, row in enumerate(dec.args[1].elts):
            try:
                shell, env, output = ast.literal_eval(row)
            except (ValueError, TypeError):
                continue
            if not isinstance(output, str) or not isinstance(env, dict):
                continue
            param_id = f"{shell}-env{i}-" + output.encode("unicode_escape").decode("ascii")
            if test.partition("[")[2].removesuffix("]") != param_id:
                continue
            if commands and {"COMP_WORDS", "COMP_CWORD"} <= env.keys():
                line, index = env["COMP_WORDS"], env["COMP_CWORD"]
                yield Case("completion", not line,
                           f"For {shell} completion with commands {', '.join(commands)}, set `COMP_WORDS` to "
                           f"{inline(json.dumps(line))} and `COMP_CWORD` to {inline(index)}. "
                           f"The completion output is {inline(output)}.", test)


def python_cases(node, test):
    body = ast.unparse(node)
    yield from completion_cases(node, body, test)
    includes, excludes = [], []
    for n in ast.walk(node):
        if not isinstance(n, ast.Assert) or not isinstance(n.test, ast.Compare) or len(n.test.ops) != 1:
            continue
        comp = n.test
        if isinstance(comp.left, ast.Constant) and isinstance(comp.left.value, str):
            if ast.unparse(comp.comparators[0]).endswith(".output"):
                if isinstance(comp.ops[0], ast.In):
                    includes.append(comp.left.value)
                elif isinstance(comp.ops[0], ast.NotIn):
                    excludes.append(comp.left.value)
        if isinstance(comp.ops[0], ast.Eq) and isinstance(comp.left, ast.Call):
            call = ast.unparse(comp.left)
            args = [*comp.left.args, *(kw.value for kw in comp.left.keywords)]
            try:
                inputs = [ast.literal_eval(arg) for arg in args]
                expected = ast.literal_eval(comp.comparators[0])
            except (ValueError, TypeError):
                continue
            if inputs and len(call) < 90 and len(repr(expected)) < 90:
                operation = ast.unparse(comp.left.func)
                yield Case("call " + operation, any(boundary(repr(value)) for value in inputs),
                           f"Calling {inline(call)} must return {inline(repr(expected))}.", test)

    for n in node.body:
        if not isinstance(n, ast.FunctionDef):
            continue
        doc = ast.get_docstring(n)
        if doc and "\n\n" in doc and "runner.invoke(" in body and "'--help'" in body:
            head, tail = doc.split("\n\n", 1)
            if head in includes and any(s in tail for s in excludes) and len(doc) <= 130:
                yield Case("short help", False, f"For command help {inline(doc)}, the group help listing shows "
                           f"{inline(head)} as the summary.", test)
        for dec in n.decorator_list:
            if isinstance(dec, ast.Attribute) and dec.attr == "group" and isinstance(dec.value, ast.Name):
                owner = dec.value.id
                pattern = (rf"(\w+) = runner\.invoke\({owner}, (\[(?:'[\w-]+'(?:, )?)+\])\)\n"
                           r"(?:\s+assert \1\.exception is None\n)?\s+assert \1\.output == ('(?:\\.|[^'\\])*')")
                for call in re.finditer(pattern, body):
                    cmd = ast.literal_eval(call[2])
                    if cmd[0] == n.name:
                        yield Case("group", False, f"After {inline('@' + owner + '.group')} registers "
                                   f"{inline(n.name)}, invoking {inline(' '.join(cmd))} from {inline(owner)} "
                                   f"prints {inline(ast.literal_eval(call[3]))}.", test)
            if not isinstance(dec, ast.Call):
                continue
            opts = {k.arg: k.value.value for k in dec.keywords if isinstance(k.value, ast.Constant)}
            reason, help_text = opts.get("deprecated"), opts.get("help")
            if isinstance(reason, str) and isinstance(help_text, str) and ".upper()" in body:
                for value in includes:
                    if value.startswith(help_text) and reason in value:
                        yield Case("short help", True, f"With help {inline(help_text)}, deprecation reason "
                                   f"{inline(reason)}, and an uppercase translation of the label, the listing "
                                   f"shows {inline(value)}.", test)

    cls = re.search(r"class (\w+)\([^)]+\):\s+group_class = (\w+)", body)
    sub = re.search(r"(\w+) = (\w+)\.group\(\)\([^\n]+\)\n\s*assert type\(\1\) is ([\w.]+)", body)
    if cls and sub and f"{sub[2]} = {cls[1]}()" in body:
        yield Case("group", cls[2] == "type", f"When {inline(cls[1])} sets `group_class` to "
                   f"{inline(cls[2])}, its `group()` decorator creates a subgroup of type {inline(sub[3])}.", test)


# Only decode C++ strings whose escape sequences also have JSON semantics.
_STRING = r'"(?:\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4})|[^"\\\r\n])*"'
_STRINGS = rf'(?:{_STRING}\s*)+'
_CPP_LITERAL = rf'(?:{_STRING}|true|false|nullptr|-?\d+(?:\.\d+)?[uUlL]*)'


def cpp_text(literals: str) -> str:
    return "".join(json.loads(s) for s in re.findall(_STRING, literals))


def cpp_cases(block, test):
    equality = (rf'JSONTEST_ASSERT_(?:STRING_)?EQUAL\(\s*({_CPP_LITERAL})\s*,\s*'
                rf'([\w.:]+)\(\s*({_CPP_LITERAL})\s*\)\s*\)')
    for expected, operation, argument in re.findall(equality, block):
        yield Case("call " + operation, boundary(argument), f"Calling {inline(operation + '(' + argument + ')')} "
                   f"must return {inline(expected)}.", test)

    member = re.search(rf'(\w+)\[({_STRING})\]\s*=\s*({_STRING});', block)
    if member:
        obj = json.dumps({json.loads(member[2]): json.loads(member[3])}, separators=(",", ":"))
        pattern = (rf'settings_\["indentation"\]\s*=\s*({_STRING});\s*'
                   rf'JSONTEST_ASSERT\(Json::writeString\(\w+,\s*{member[1]}\)\s*==\s*({_STRINGS})\);')
        for option, result in re.findall(pattern, block):
            indent = cpp_text(option)
            setting = "an empty indentation string" if not indent else f"indentation {inline(option)}"
            yield Case("indent", not indent, f"Writing {inline(obj)} with {setting} must emit "
                       f"{inline(cpp_text(result))}.", test)

    # A single object in a writer test may distinguish a JSON null from a
    # string with the same spelling. Check both the input fields and the
    # independently asserted output, which may also contain other fields.
    expected = re.search(rf'const Json::String (\w+)\(({_STRINGS})\);', block)
    output = re.search(r'const Json::String (\w+) = Json::writeString\(\w+, (\w+)\);', block)
    if expected and output and f"JSONTEST_ASSERT_STRING_EQUAL({expected[1]}, {output[1]})" in block:
        obj_text = cpp_text(expected[2])
        nulls = re.search(rf'{output[2]}\[({_STRING})\] = Json::nullValue;', block)
        strings = re.search(rf'{output[2]}\[({_STRING})\] = "null";', block)
        if nulls and strings and obj_text.lstrip().startswith("{"):
            try:
                obj = json.loads(obj_text)
            except ValueError:
                obj = {}
            key, literal = json.loads(nulls[1]), json.loads(strings[1])
            if isinstance(obj, dict) and key in obj and obj[key] is None and obj.get(literal) == "null":
                quoted = inline(json.dumps(obj[literal]))
                yield Case("value", False, f"In an object with a null in {inline(key)} and the text {quoted} "
                           f"in {inline(literal)}, emit the JSON token `null` for the first field and the "
                           f"quoted string {quoted} for the second.", test)

    binary = re.search(rf'Json::String (\w+)\(({_STRING}), (\d+)\);', block)
    escaped = re.search(r'Json::String (\w+)\(R"\(([^)]*)\)"\);', block)
    if binary and escaped and int(binary[3]) == len(cpp_text(binary[2]).encode()) + 1:
        written = re.search(rf'(\w+) = {binary[1]};.*?Json::String (\w+) = Json::writeString\(\w+, \1\);', block, re.S)
        if written and f"JSONTEST_ASSERT_STRING_EQUAL({escaped[1]}, {written[2]})" in block:
            yield Case("value", True, f"A {binary[3]}-byte string containing {inline(cpp_text(binary[2]))} "
                       f"followed by a NUL byte must be written as {inline(escaped[2])}.", test)

    # Keep each reader assertion paired with its own input document.
    docs = list(re.finditer(rf'char const (\w+)\[\]\s*=\s*({_STRINGS});', block))
    for i, doc in enumerate(docs):
        assertions = block[doc.end():docs[i + 1].start() if i + 1 < len(docs) else len(block)]
        if f"reader->parse({doc[1]}," not in assertions or 'settings_["failIfExtra"] = true' not in block:
            continue
        document = cpp_text(doc[2])
        if len(document) > 100:
            continue
        prefix = f"With `failIfExtra` enabled, parsing {inline(document)}"
        value = re.search(r'JSONTEST_ASSERT_EQUAL\((true|false),\s*\w+\.asBool\(\)\);', assertions)
        error = re.search(rf'JSONTEST_ASSERT_STRING_EQUAL\(({_STRINGS}),\s*errs\);', assertions)
        if error and "JSONTEST_ASSERT(!ok)" in assertions:
            yield Case("comment", True, f"{prefix} must fail with {inline(cpp_text(error[1]))}.", test)
        elif value and "JSONTEST_ASSERT(ok)" in assertions:
            yield Case("comment", False, f"{prefix} must succeed with the boolean value {inline(value[1])}.", test)


def data_case(root, test):
    name, _, writer = test[5:].partition(" ")
    path = root / "test/data" / name
    expected = path.with_suffix(".expected")
    if not path.is_file() or not expected.is_file():
        return
    src, result = path.read_text().strip(), expected.read_text().strip()
    if len(src) > 70 or not result.startswith(".=") or len(result) > 90 or "\n" in result:
        return
    try:
        before, after = json.loads(src), json.loads(result[2:])
    except ValueError:
        return
    if type(before) is type(after) and before == after:
        yield Case("value", boundary(src), f"For input {inline(src)}, a parse/write/parse round trip "
                   f"with {inline(writer.strip('[]') or 'StyledWriter')} must preserve the JSON value "
                   f"{inline(result[2:])}.", test)


def ts_cases(block, test):
    # Indirect helpers are observable through issue paths or schema identity.
    path = re.search(r"const (\w+) = (\[[^\]\n]*\]);", block)
    data = re.search(r"const data = (\{[^}\n]*\});", block)
    result = re.search(r"issues\[0\]\.path\)\.toEqual\((\[[^\]\n]*\])\)", block)
    if path and data and result and f"path: {path[1]}" in block:
        yield Case("path", False, f"When parsing {inline(data[1])}, a field that reports path {inline(path[2])} "
                   f"must produce an issue at {inline(result[1])}.", test)
        repeats = re.search(r"for \(let i = 0; i < (\d+); i\+\+\)\s*expect\(", block)
        original = re.search(rf"expect\({path[1]}\)\.toEqual\((\[[^\]\n]*\])\)", block)
        if repeats and original:
            yield Case("path", True, f"Reusing the same path for {repeats[1]} parses must give "
                       f"{inline(result[1])} each time and leave the caller's path at {inline(original[1])}.", test)

    schema = re.search(r"const schema = z\.object\((\{[^}\n]*\})\);", block)
    handler = re.search(r"visit\(schema, \{ (\w+): \(\) => z\.(\w+)\(\) \}\)", block)
    parsed = re.search(r"expect\(result\.parse\((\{[^}]*\})(?: as any)?\)\)\.toEqual\((\{[^}]*\})\)", block)
    if schema and handler and parsed:
        yield Case("visit", False, f"Visit the object schema {inline(schema[1])} with a handler that replaces "
                   f"{handler[1]} schemas with {handler[2]} schemas. Parsing {inline(parsed[1])} with the "
                   f"result must return {inline(parsed[2])}.", test)
    inner = re.search(r"const (\w+) = z\.object\((\{[^}\n]*\})\);", block)
    calls = re.search(r"expect\(calls\)\.toBe\((\d+)\)", block)
    if inner and schema and calls and "calls++" in block and len(re.findall(rf":\s*{inner[1]}\b", schema[1])) >= 2:
        yield Case("visit", True, f"When {inline(schema[1])} shares one {inline(inner[2])} schema between two "
                   f"fields, a visit must call the callback {calls[1]} times in total.", test)

    for call, argument, expected in re.findall(
            r'expect\(([\w.]+\.parse)\(([^()\n]+?)\)\)\.to(?:Equal|Be)\(([^()\n]+?)\);', block):
        if len(argument) + len(expected) <= 100 and re.match(r'''[\[{"'\d-]|true\b|false\b|null\b''', argument):
            yield Case("call " + call, boundary(argument), f"Calling {inline(call + '(' + argument + ')')} "
                       f"must return {inline(expected)}.", test)


def examples(reporter: Reporter, function: str, targets: list[str]) -> tuple[Case, Case] | None:
    """Select two different, test-backed observations about the same behaviour."""
    cases = []
    cpp = reporter.upstream / "src/test_lib_json/main.cpp"
    cpp_source = cpp.read_text() if reporter.lang == "cpp" and cpp.exists() else ""
    for test in sorted(set(targets)):
        if reporter.lang == "python" and "::" in test:
            module = reporter.upstream / test_module_path(test)
            if module.exists() and (node := python_tests(module).get(test_function(test))):
                cases.extend(python_cases(node, test))
        elif reporter.lang == "typescript":
            rel, name = ts_split(test)
            path = reporter.upstream / reporter.pkg / rel
            if path.is_file() and (block := reporter.ts.blocks(path).get(name)):
                cases.extend(ts_cases(block, test))
        elif test.startswith("unit/"):
            fixture, _, name = test[5:].partition("/")
            if span := cpp_fixture_span(cpp_source, fixture, name):
                cases.extend(cpp_cases(cpp_source[slice(*span)], test))
        elif test.startswith("data/"):
            cases.extend(data_case(reporter.upstream, test))

    name = words(function)
    # Two helpers may break the same end-to-end tests. Prefer their closest topic,
    # then direct assertions over round-trip fixtures, with stable tie breaking.
    def relevance(topic):
        operation = re.split(r"::|\.", topic.removeprefix("call "))[-1]
        return words(operation) not in name, topic.startswith("call "), topic

    topics = sorted({c.topic for c in cases}, key=relevance)
    for topic in topics:
        normal = [c for c in cases if c.topic == topic and not c.edge]
        edges = [c for c in cases if c.topic == topic and c.edge]
        if normal and edges:
            regular = min(normal, key=lambda c: (c.test.startswith("data/"), len(c.text)))
            edge = min(edges, key=lambda c: c.test.startswith("data/"))
            return regular, edge
    return None
