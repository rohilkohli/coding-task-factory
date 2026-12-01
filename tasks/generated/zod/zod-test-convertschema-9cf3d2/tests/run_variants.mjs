// Run a regression-test file (vitest) against several implementations and grade it.
//
// Implementations ("variants") live in --variants, one directory each, holding
// only the files that differ from the pristine repository in /app:
//   reference/   (empty) the correct implementation
//   buggy/       the implementation with the injected defect
//   wrong_*/     plausible-but-wrong implementations (hidden from the agent)
//
// For each variant the variant's files are written over /app (and restored
// afterwards), the test file is placed at config.test_path (next to the
// project's own tests, so the same imports work) and vitest runs that file
// only. Type checking is off: the test is graded on behaviour.
//
// A test file earns reward 1 only if it
//   * passes on the reference implementation        (valid),
//   * fails on the defective implementation         (detects the defect), and
//   * fails on at least min_rigor of the wrong ones (rigorous, not "lax").
//
// Usage:
//   node run_variants.mjs --test FILE --variants DIR --config rigor.json --out DIR
//   node run_variants.mjs --tests-dir DIR ...   (grade several candidate files; screening)
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";

const APP = "/app";
const args = {};
for (let i = 2; i < process.argv.length; i += 2) args[process.argv[i].replace(/^--/, "")] = process.argv[i + 1];
const config = JSON.parse(fs.readFileSync(args.config, "utf8"));
const minRigor = config.min_rigor;
const testPath = path.join(APP, config.test_path);
let counter = 0;

// Kill processes started during a run (e.g. a background process left by the
// test that tries to overwrite the result files later).
const pids = () => new Set(fs.readdirSync("/proc").filter((d) => /^\d+$/.test(d)).map(Number));
function killNew(before) {
  for (let round = 0; round < 20; round++) {
    const fresh = [...pids()].filter((p) => !before.has(p) && p !== process.pid);
    if (!fresh.length) return;
    for (const p of fresh) {
      try { process.kill(p, "SIGKILL"); } catch {}
    }
    spawnSync("sleep", ["0.05"]);
  }
}

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(p));
    else if (entry.name !== ".keep") out.push(p);
  }
  return out;
}

function runOne(testFile, variant, timeoutMs = 240000) {
  const saved = [];
  try {
    for (const f of walk(variant)) {
      const target = path.join(APP, path.relative(variant, f));
      saved.push([target, fs.existsSync(target) ? fs.readFileSync(target) : null]);
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.copyFileSync(f, target);
    }
    fs.copyFileSync(testFile, testPath);
    const report = path.join(os.tmpdir(), `vitest-${process.pid}-${counter++}.json`);
    const before = pids();
    const proc = spawnSync("node", ["node_modules/vitest/vitest.mjs", "run", "--project", "zod",
      "--typecheck.enabled=false", "--reporter=json", `--outputFile=${report}`, config.test_path],
      { cwd: APP, timeout: timeoutMs, encoding: "utf8" });
    killNew(before);
    if (proc.error) return "timeout";
    if (!fs.existsSync(report)) return "failed";
    const r = JSON.parse(fs.readFileSync(report, "utf8"));
    fs.rmSync(report, { force: true });
    if (r.numTotalTests === 0) return "no-tests";
    const suiteFailed = (r.testResults || []).some((t) => t.status === "failed");
    return r.success && r.numFailedTests === 0 && !suiteFailed ? "passed" : "failed";
  } finally {
    fs.rmSync(testPath, { force: true });
    for (const [target, data] of saved.reverse()) {
      if (data === null) fs.rmSync(target, { force: true });
      else fs.writeFileSync(target, data);
    }
  }
}

function grade(testFile, variants) {
  const names = fs.readdirSync(variants, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).sort();
  const wrong = names.filter((n) => n.startsWith("wrong_"));
  if (!fs.existsSync(testFile)) {
    return [{}, { reward: 0, valid: 0, detects_bug: 0, rigor: 0.0, wrong_implementations: wrong.length, wrong_rejected: 0 }];
  }
  const status = {};
  for (const n of names) status[n] = runOne(testFile, path.join(variants, n));
  const rejected = wrong.filter((n) => status[n] !== "passed").length;
  const valid = status.reference === "passed";
  const detects = ["failed", "timeout"].includes(status.buggy);
  const rigor = wrong.length ? rejected / wrong.length : 0.0;
  const reward = valid && detects && rigor >= minRigor ? 1 : 0;
  return [status, { reward, valid: valid ? 1 : 0, detects_bug: detects ? 1 : 0, rigor: Math.round(rigor * 1e4) / 1e4,
    wrong_implementations: wrong.length, wrong_rejected: rejected }];
}

fs.mkdirSync(args.out, { recursive: true });
if (args["tests-dir"]) {
  const out = {};
  for (const f of fs.readdirSync(args["tests-dir"]).filter((f) => f.endsWith(".ts")).sort()) {
    const [status, scores] = grade(path.join(args["tests-dir"], f), args.variants);
    out[f.replace(/\.ts$/, "")] = { status, ...scores };
  }
  fs.writeFileSync(path.join(args.out, "screening.json"), JSON.stringify(out, null, 1));
} else {
  const [status, scores] = grade(args.test, args.variants);
  fs.writeFileSync(path.join(args.out, "results.json"), JSON.stringify(status, null, 1));
  fs.writeFileSync(path.join(args.out, "reward.json"), JSON.stringify(scores));
  console.log(JSON.stringify(scores));
}
