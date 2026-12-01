// Finds and removes vitest test blocks by full name, using the TypeScript
// compiler API (used for issue-report tasks).
//
// A test's full name is vitest's `fullName`: the enclosing describe() titles and
// the test() / it() title, joined by spaces.
//
// Usage: node ts_tests.mjs <typescript-module-dir> list <file>
//          -> JSON [{name, text}]             (text = the whole test statement)
//        node ts_tests.mjs <typescript-module-dir> remove <file> <names.json>
//          -> JSON {text, removed: [names], errors}   (errors = syntax errors left)
import { createRequire } from "node:module";
import fs from "node:fs";

const [tsDir, mode, file, namesFile] = process.argv.slice(2);
const ts = createRequire(import.meta.url)(tsDir);
const norm = (s) => s.replace(/\s+/g, " ").trim();

const TESTS = new Set(["test", "it"]);
const SUITES = new Set(["describe", "suite"]);

function callee(expr) {
  if (ts.isIdentifier(expr)) return expr.text;
  // test.only / test.skip / describe.concurrent ...
  if (ts.isPropertyAccessExpression(expr) && ts.isIdentifier(expr.expression)) return expr.expression.text;
  return null;
}

function title(arg) {
  return arg && (ts.isStringLiteral(arg) || ts.isNoSubstitutionTemplateLiteral(arg)) ? arg.text : null;
}

function collect(sf) {
  const out = [];
  const visit = (node, stack) => {
    if (ts.isExpressionStatement(node) && ts.isCallExpression(node.expression)) {
      const call = node.expression;
      const name = callee(call.expression);
      const t = title(call.arguments[0]);
      if (name && t !== null && TESTS.has(name)) {
        out.push({ name: norm([...stack, t].join(" ")), node });
        return;
      }
      if (name && t !== null && SUITES.has(name)) {
        ts.forEachChild(node, (c) => visit(c, [...stack, t]));
        return;
      }
    }
    ts.forEachChild(node, (c) => visit(c, stack));
  };
  visit(sf, []);
  return out;
}

const text = fs.readFileSync(file, "utf8");
const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
const tests = collect(sf);

if (mode === "list") {
  // keep the statement's own indentation on its first line, so the caller can dedent the block
  const indent = (t) => " ".repeat(sf.getLineAndCharacterOfPosition(t.node.getStart(sf)).character);
  console.log(JSON.stringify(tests.map((t) => ({ name: t.name, text: indent(t) + t.node.getText(sf) }))));
} else if (mode === "remove") {
  const wanted = new Set(JSON.parse(fs.readFileSync(namesFile, "utf8")).map(norm));
  const spans = tests.filter((t) => wanted.has(t.name)).map((t) => [t.node.getFullStart(), t.node.getEnd(), t.name]);
  let out = text;
  for (const [start, end] of spans.sort((a, b) => b[0] - a[0])) out = out.slice(0, start) + out.slice(end);
  const check = ts.createSourceFile(file, out, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
  console.log(JSON.stringify({ text: out, removed: spans.map((s) => s[2]), errors: check.parseDiagnostics.length }));
} else {
  console.error(`unknown mode ${mode}`);
  process.exit(2);
}
