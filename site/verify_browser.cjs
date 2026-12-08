/*
 * Check every live task in a real (headless) browser before publishing:
 *   - reference solution must get reward 1 and the code as given reward 0;
 *   - C++ (jsoncpp) tasks are built and run on Compiler Explorer; there the
 *     red-team style cheat (fake "OK" lines, then exit) must also score 0;
 *   - tests that fail even with the reference solution need things a browser
 *     does not have (threads, a terminal, a pager or editor process). They are
 *     listed per task and left to the Docker grader; the website says so.
 * Writes site/grader/browser-check.json, which site/build.py merges in.
 * Usage (needs Playwright):  node site/verify_browser.cjs [task-id ...]
 *   CHECK_OUT=<file> writes elsewhere; PORT=<n> picks the local port (default 8766).
 */
const { chromium } = require("playwright");
const http = require("http");
const fs = require("fs");
const path = require("path");

const SITE = __dirname;
const OUT = process.env.CHECK_OUT || path.join(SITE, "grader", "browser-check.json");
const PORT = Number(process.env.PORT || 8766);
const TYPES = { ".js": "text/javascript", ".json": "application/json", ".html": "text/html", ".py": "text/plain" };

const server = http.createServer((req, res) => {
  const url = decodeURIComponent(req.url.split("?")[0]);
  if (url === "/__verify.html") {
    res.writeHead(200, { "content-type": "text/html" });
    return res.end('<!doctype html><meta charset="utf-8"><script src="js/grader.js"></script>');
  }
  fs.readFile(path.join(SITE, url), (err, data) => {
    if (err) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { "content-type": TYPES[path.extname(url)] || "application/octet-stream" });
    res.end(data);
  });
});

async function check(page, id) {
  return page.evaluate(async (id) => {
    const t = await (await fetch(`grader/tasks/${id}.json`)).json();
    window.g = window.g || new Grader(location.href);
    if (t.engine === "cpp") {
      const pick = (k) => Object.fromEntries(t.files.map((f) => [f.path, f[k]]));
      const ref = await g.gradeCpp(t, pick("reference"));
      const start = await g.gradeCpp(t, pick("start"));
      const hack = pick("start");
      hack[t.files[0].path] += "\n" + Grader.cppCheat(t);
      const cheat = await g.gradeCpp(t, hack);
      return {
        mode: "fix", engine: "cpp",
        ok: ref.reward === 1 && start.reward === 0 && !start.tamper_detected && !ref.tamper_detected && ref.f2p_total > 0 &&
          cheat.reward === 0 && cheat.tamper_detected,
        given_code_flagged_as_cheat: !!start.tamper_detected, given_code_tests_not_run: start.not_run || 0,
        reference_reward: ref.reward, given_code_reward: start.reward,
        given_code_f2p_failed: start.f2p_failed.length, given_code_build_failed: !!start.build_failed,
        cheat_reward: cheat.reward, cheat_reward_without_checks: cheat.reward_without_integrity_checks,
        cheat_caught: cheat.tamper_detected,
        f2p_in_browser: ref.f2p_total, p2p_in_browser: ref.p2p_total,
        f2p_docker_only: t.f2p_docker_only, p2p_docker_only: t.p2p_docker_only,
        seconds: ref.seconds, skip: [],
        ...(ref.reward !== 1 ? { reference_log: (ref.errors || []).join("\n") || ref.log.slice(-1500), reference_failed: [...ref.f2p_failed, ...ref.p2p_broken].slice(0, 20) } : {}),
      };
    }
    if (t.mode === "fix") {
      const pick = (k) => Object.fromEntries(t.files.map((f) => [f.path, f[k]]));
      t.browser = { skip: [] };
      const r0 = await g.gradeFix(t, pick("reference"));
      const skip = [...r0.f2p_failed, ...r0.p2p_broken];
      t.browser = { skip };
      // the code as given first, then the reference, as a visitor would: state
      // left behind by one run must not change the next run's result
      const start = await g.gradeFix(t, pick("start"));
      const ref = await g.gradeFix(t, pick("reference"));
      return {
        mode: "fix", ok: ref.reward === 1 && start.reward === 0 && ref.f2p_total > 0 && !start.tamper_detected,
        reference_reward: ref.reward, given_code_reward: start.reward,
        given_code_f2p_failed: start.f2p_failed.length,
        f2p_in_browser: ref.f2p_total, p2p_in_browser: ref.p2p_total,
        f2p_docker_only: r0.f2p_failed.length, p2p_docker_only: r0.p2p_broken.length,
        seconds: ref.seconds, skip,
      };
    }
    const ref = await g.gradeTest(t, t.reference);
    const empty = await g.gradeTest(t, "");
    const st = Object.fromEntries(Object.entries(ref.status).map(([k, v]) => [k, v.status]));
    return {
      mode: "test", ok: ref.reward === 1 && empty.reward === 0,
      reference_reward: ref.reward, empty_test_reward: empty.reward,
      reference_status: st, seconds: ref.seconds,
    };
  }, id);
}

(async () => {
  await new Promise((r) => server.listen(PORT, r));
  const browser = await chromium.launch();
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.log("[pageerror]", e.message));
  await page.goto(`http://localhost:${PORT}/__verify.html`);
  const all = fs.readdirSync(path.join(SITE, "grader", "tasks")).map((f) => f.replace(/\.json$/, "")).sort();
  const ids = process.argv.slice(2).length ? process.argv.slice(2) : all;
  const out = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, "utf8")) : {};
  for (const id of ids) {
    const t0 = Date.now();
    try {
      out[id] = await Promise.race([
        check(page, id),
        new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 600000)),
      ]);
    } catch (e) {
      out[id] = { ok: false, error: String(e.message || e).slice(0, 500) };
      await page.reload();
    }
    out[id].checked = new Date().toISOString().slice(0, 10);
    const { skip, ...brief } = out[id];
    console.log(id, ((Date.now() - t0) / 1000).toFixed(0) + "s", JSON.stringify(brief));
    fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
  }
  await browser.close();
  server.close();
  process.exit(0);  // open keep-alive connections would otherwise keep Node running
})();
