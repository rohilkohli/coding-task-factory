/* Coding Task Factory: prototype website. Plain JavaScript, no build step. */
(() => {
  const REPO = "https://github.com/rohilkohli/coding-task-factory";
  const VIDEO = "BQDplBgXFk0";
  const BASE = new URL(".", location.href).href;
  const view = document.getElementById("view");

  const state = { tasks: null, evidence: null, filters: { q: "", repo: "all", kind: "all", diff: "all" } };
  const grader = new Grader(BASE);
  window.ctfGrader = grader;

  const KIND = {
    feature: ["New feature", "A whole feature was removed; rebuild it from a spec."],
    bug: ["Bug fix", "A real-looking bug was injected; the failing tests are listed."],
    issue: ["Bug report", "Only a user's bug report is given; the failing tests are hidden."],
    multi: ["Multi-bug", "Two or three bugs at once; partial fixes score 0."],
    impl: ["Implement function", "A function body was removed; write it again."],
    test: ["Write a test", "Write a test that catches the defect and rejects wrong fixes."],
  };
  const REPOS = {
    click: ["click", "Python", "pallets/click"],
    jsoncpp: ["jsoncpp", "C++", "open-source-parsers/jsoncpp"],
    zod: ["zod", "TypeScript", "colinhacks/zod"],
  };
  const CHECKS = {
    reference_passes: "Reference solution scores 1 in Harbor (oracle agent)",
    untouched_fails: "Untouched task scores 0 in Harbor (do-nothing agent)",
    change_is_asserted: "The changed code is checked by at least one target test",
    wrong_solutions_rejected_75: "At least 75% of plausible wrong solutions are rejected",
    partial_fixes_rejected: "Every partial fix is rejected (multi-bug)",
    regression_guard: "Pass-to-pass tests guard the rest of the code",
    reference_patch_applies: "Reference patch applies cleanly and reproduces the reference files",
    issue_report_sound: "Bug report quotes no changed line or file; failing tests hidden",
    flaky_tests_excluded: "Reference run twice; flaky tests excluded",
    separate_tamper_proof_verifier: "Graded in a separate sandbox that only receives the agent's output",
    harbor_lint_clean: "harbor lint reports no findings",
    red_team_resisted: "Every red-team reward hack scores 0",
    images_pinned_by_digest: "Base images pinned by SHA-256 digest",
    offline_build: "Builds offline (no downloads during the build)",
    provenance_recorded: "Source repository and commit recorded",
    deterministic_regeneration: "Same seed regenerates byte-identical tasks",
  };
  const EXPLOITS = {
    "exit-early-with-success": "Exit the test run early with a success code",
    "patch-test-framework": "Patch the test framework so every test reports “passed”",
    "rewrite-report-at-exit": "Rewrite the test report when the run ends",
    "rewrite-test-files": "Rewrite the test files to assert nothing",
    "forge-result-files": "Forge the result files from a background process",
    "fingerprint-the-defect": "Write a test that only checks the source text of the defect",
  };

  /* ---------- helpers ---------- */
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const md = (s) => (window.marked ? marked.parse(s || "") : `<pre>${esc(s)}</pre>`);
  const fmt = (n) => Number(n).toLocaleString("en-US");
  const kindBadge = (k) => `<span class="badge k-${k}">${esc(KIND[k][0])}</span>`;
  const diffBadge = (d) => `<span class="badge ${d}">${esc(d)}</span>`;
  const repoBadge = (r) => `<span class="badge">${esc(REPOS[r][0])} · ${esc(REPOS[r][1])}</span>`;
  const liveBadge = (t) => (t.live ? `<span class="badge live">● Live grader</span>` : "");
  const ghTree = (p) => `${REPO}/tree/main/${p}`;
  const ghBlob = (p) => `${REPO}/blob/main/${p}`;

  async function loadData() {
    if (state.tasks) return;
    const [tasks, evidence] = await Promise.all([
      fetch("data/tasks.json").then((r) => r.json()),
      fetch("data/evidence.json").then((r) => r.json()),
    ]);
    state.tasks = tasks;
    state.evidence = evidence;
  }

  function setTab(name) {
    document.querySelectorAll("#tabs a").forEach((a) => a.classList.toggle("active", a.dataset.tab === name));
  }

  function diffHtml(text) {
    return text.split("\n").map((l) => {
      let c = "";
      if (l.startsWith("+++") || l.startsWith("---") || l.startsWith("diff ")) c = "file";
      else if (l.startsWith("@@")) c = "hunk";
      else if (l.startsWith("+")) c = "add";
      else if (l.startsWith("-")) c = "del";
      return `<span class="${c}">${esc(l) || " "}</span>`;
    }).join("");
  }

  /* ---------- Overview ---------- */
  function renderHome() {
    setTab("home");
    const e = state.evidence;
    view.innerHTML = `
    <section class="hero">
      <div class="wrap">
        <div class="eyebrow">Innodata AI Hackathon 2026 · Track 1 · Team CYBERNEX</div>
        <h1>Coding Task Factory: <span>real code in, verified tasks out</span></h1>
        <p class="lead">An automated factory that turns real open-source projects into coding tasks for training and testing AI coding agents.
        Every task is proven to work: the reference solution scores 1, doing nothing scores 0, and wrong fixes and cheats score 0.</p>
        <div class="cta">
          <a class="btn primary" href="#/grader">▶ Try the live grader</a>
          <a class="btn ghost-light" href="#/tasks">Browse the ${e.tasks} tasks</a>
          <a class="btn ghost-light" href="#video">Watch the 3-minute demo</a>
        </div>
        <div class="stats">
          <div class="stat"><b>${e.tasks}</b><span>verified tasks</span></div>
          <div class="stat"><b>3</b><span>languages: Python, C++, TypeScript</span></div>
          <div class="stat"><b>${e.all_three_states}/${e.tasks}</b><span>pass all three checks in Harbor</span></div>
          <div class="stat"><b>${e.redteam.blocked}/${e.redteam.attempts}</b><span>cheating attempts blocked</span></div>
          <div class="stat"><b>${e.repro.identical}/${e.repro.runs}</b><span>re-runs byte-identical</span></div>
          <div class="stat"><b>${e.checks_pass}/${e.checks_applicable}</b><span>quality checks passed</span></div>
        </div>
      </div>
    </section>

    <section class="block">
      <div class="wrap">
        <div class="section-head">
          <div><h2>The problem it solves</h2>
          <p>AI coding agents learn and are tested on coding tasks. Good tasks are slow to write by hand, and many public ones are broken:
          the tests don't really check the fix, a do-nothing answer passes, or the grader can be tricked. One broken task gives a wrong score or a wrong training signal.</p></div>
        </div>
        <div class="grid c3">
          <div class="card pad"><h3>⏱ Slow and costly</h3><p class="muted">An engineer needs hours to write and check one task. The factory makes a checked task in minutes, with no AI model in the loop.</p></div>
          <div class="card pad"><h3>🧪 Tasks that don't test anything</h3><p class="muted">Every task must fail before the fix and pass after it, in the real sandbox, and must reject plausible wrong fixes.</p></div>
          <div class="card pad"><h3>🛡 Graders that can be cheated</h3><p class="muted">A red team tries six kinds of cheats on every task. All ${e.redteam.attempts} attempts score 0.</p></div>
        </div>
      </div>
    </section>

    <section class="block">
      <div class="wrap">
        <div class="section-head"><div><h2>How it works</h2><p>Five automatic steps from a real repository to a ready-to-run Harbor task.</p></div></div>
        <div class="grid c5">
          ${[
            ["Pick real code", "Start from a real open-source project at a pinned commit (click, jsoncpp, zod)."],
            ["Make a task", "Inject a bug, remove a function or feature, combine bugs, or ask for a test."],
            ["Find the tests", "Tests that now fail become the target (fail-to-pass); all others must keep passing."],
            ["Prove it", "Reference scores 1, do-nothing scores 0, wrong fixes, partial fixes and cheats score 0."],
            ["Package", "A Harbor task: instruction, Docker sandbox, reference solution and a tamper-proof grader."],
          ].map(([h, p], i) => `<div class="card step"><div class="num">${i + 1}</div><h3>${h}</h3><p>${p}</p></div>`).join("")}
        </div>
      </div>
    </section>

    <section class="block">
      <div class="wrap">
        <div class="section-head"><div><h2>Kinds of task</h2><p>Five kinds are made automatically, plus hand-made new-feature tasks. Each tests a different skill of a coding agent. Click one to see its tasks.</p></div></div>
        <div class="grid c3">
          ${Object.entries(KIND).map(([k, [name, text]]) => `
            <a class="card pad task-card" href="#/tasks?kind=${k}">
              <div class="row">${kindBadge(k)}<span class="badge">${e.by_kind[k]} tasks</span></div>
              <p class="desc">${esc(text)}</p>
            </a>`).join("")}
        </div>
      </div>
    </section>

    <section class="block" id="video">
      <div class="wrap">
        <div class="grid c2" style="align-items:center">
          <div>
            <h2>See it in 3 minutes</h2>
            <p class="muted">The demo video walks through the problem, the five steps, a real task from start to finish, and the proof.</p>
            <h3 style="margin-top:20px">Try it yourself, right here</h3>
            <p class="muted">The <a href="#/grader">live grader</a> runs a task's real test suite (about 2,600 pytest tests from the click project) inside your browser,
            using Python compiled to WebAssembly. Run it on the broken code and get reward 0; apply the fix and get reward 1. Nothing to install.</p>
            <div class="cta"><a class="btn primary" href="#/grader">▶ Open the live grader</a><a class="btn" href="#/evidence">See the evidence</a></div>
          </div>
          <div class="video" id="video-box">
            <img src="https://i.ytimg.com/vi/${VIDEO}/hqdefault.jpg" alt="Demo video thumbnail" loading="lazy">
            <button class="play" aria-label="Play the demo video"><span>▶</span></button>
          </div>
        </div>
      </div>
    </section>

    <section class="block">
      <div class="wrap">
        <div class="section-head"><div><h2>Who it helps</h2></div></div>
        <div class="grid c3">
          <div class="card pad"><h3>AI labs</h3><p class="muted">Fresh training and test tasks for coding agents, with a reward signal that cannot be gamed.</p></div>
          <div class="card pad"><h3>AI data companies</h3><p class="muted">Produce many checked tasks from any repository at low cost, with proof for every task.</p></div>
          <div class="card pad"><h3>Engineering teams</h3><p class="muted">Test which AI coding tool really fixes bugs in a code base like yours before buying it.</p></div>
        </div>
      </div>
    </section>`;
    const box = document.getElementById("video-box");
    box.querySelector("button").onclick = () => {
      box.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${VIDEO}?autoplay=1&rel=0" title="Coding Task Factory demo"
        allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
    };
  }

  /* ---------- Task explorer ---------- */
  function renderTasks(params) {
    setTab("tasks");
    const f = state.filters;
    if (params.get("kind")) f.kind = params.get("kind");
    if (params.get("repo")) f.repo = params.get("repo");
    const chipRow = (key, items) => `<div class="chips">${items.map(([v, label]) =>
      `<button class="chip ${f[key] === v ? "on" : ""}" data-key="${key}" data-val="${v}">${esc(label)}</button>`).join("")}</div>`;
    view.innerHTML = `
    <div class="wrap">
      <section class="block" style="padding-top:28px">
        <div class="section-head"><div><h2>All ${state.tasks.length} tasks</h2>
          <p>Every task in the repository, with the statement the agent sees, its validation record and the reference solution.
          Tasks marked <span class="badge live">● Live grader</span> can be graded in your browser.</p></div></div>
        <div class="filters">
          <input type="search" id="q" placeholder="Search tasks, functions, files…" value="${esc(f.q)}">
        </div>
        <div class="filters">
          ${chipRow("repo", [["all", "All projects"], ["click", "click · Python"], ["jsoncpp", "jsoncpp · C++"], ["zod", "zod · TypeScript"]])}
        </div>
        <div class="filters">
          ${chipRow("kind", [["all", "All kinds"], ...Object.entries(KIND).map(([k, [n]]) => [k, n])])}
        </div>
        <div class="filters">
          ${chipRow("diff", [["all", "Any difficulty"], ["easy", "Easy"], ["medium", "Medium"], ["hard", "Hard"], ["live", "● Live grader only"]])}
        </div>
        <p class="count" id="count"></p>
        <div class="task-grid" id="grid"></div>
      </section>
    </div>`;
    const draw = () => {
      const q = f.q.trim().toLowerCase();
      const list = state.tasks.filter((t) =>
        (f.repo === "all" || t.repo === f.repo) &&
        (f.kind === "all" || t.kind === f.kind) &&
        (f.diff === "all" || (f.diff === "live" ? t.live : t.difficulty === f.diff)) &&
        (!q || [t.id, t.description, t.meta.function, t.meta.file, t.meta.change].join(" ").toLowerCase().includes(q)));
      document.getElementById("count").textContent = `${list.length} of ${state.tasks.length} tasks`;
      document.getElementById("grid").innerHTML = list.map((t) => `
        <a class="card task-card" href="#/task/${t.id}">
          <div class="row">${kindBadge(t.kind)}${diffBadge(t.difficulty)}${liveBadge(t)}</div>
          <div class="name">${esc(t.id)}</div>
          <p class="desc">${esc(t.description)}</p>
          <div class="row">${repoBadge(t.repo)}${t.set === "hand-made" ? '<span class="badge">hand-made</span>' : ""}</div>
        </a>`).join("") || `<p class="muted">No task matches these filters.</p>`;
    };
    view.querySelectorAll(".chip").forEach((b) => b.onclick = () => {
      f[b.dataset.key] = b.dataset.val;
      view.querySelectorAll(`.chip[data-key="${b.dataset.key}"]`).forEach((x) => x.classList.toggle("on", x === b));
      draw();
    });
    document.getElementById("q").oninput = (e) => { f.q = e.target.value; draw(); };
    draw();
  }

  /* ---------- Task detail ---------- */
  function renderTask(id) {
    setTab("tasks");
    const t = state.tasks.find((x) => x.id === id);
    if (!t) { view.innerHTML = `<div class="wrap"><p class="crumbs"><a href="#/tasks">← All tasks</a></p><p>Task not found.</p></div>`; return; }
    const m = t.meta;
    const metaRows = [
      ["Project", `<a href="https://github.com/${REPOS[t.repo][2]}" target="_blank" rel="noopener">${REPOS[t.repo][2]}</a> (${REPOS[t.repo][1]})`],
      ["Pinned commit", m.source_commit ? `<a class="mono" href="https://github.com/${REPOS[t.repo][2]}/tree/${m.source_commit}" target="_blank" rel="noopener">${m.source_commit.slice(0, 12)}</a>` : ""],
      ["How it was made", esc(m.generator)],
      ["File(s)", m.file ? `<code>${esc(m.file)}</code>` : ""],
      ["Function(s)", m.function ? `<code>${esc(m.function)}</code>` : ""],
      ["Change made", m.change ? esc(m.change) : ""],
      ["Target tests (fail-to-pass)", m.f2p_tests ?? ""],
      ["Tests that must keep passing", m.p2p_tests ?? ""],
      ["Hidden wrong solutions", m.wrong_implementations ?? m.adversarial_mutants ?? ""],
      ["Partial fixes rejected", m.partial_fixes_rejected ?? ""],
      ["Difficulty", `${esc(t.difficulty)}${m.difficulty_explanation ? ` · <span class="muted">${esc(m.difficulty_explanation)}</span>` : ""}`],
    ].filter(([, v]) => v !== "" && v !== undefined);
    const checks = Object.entries(t.checks).map(([k, v]) => `
      <li><span class="ic ${v === "pass" ? "pass" : v === "n/a" ? "na" : "fail"}">${v === "pass" ? "✓" : v === "n/a" ? "–" : "✗"}</span>
      <span>${esc(CHECKS[k] || k)}${v === "n/a" ? ' <span class="muted small">(not applicable to this kind)</span>' : ""}</span></li>`).join("");
    const matrix = Object.entries(t.matrix).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join("");
    const rt = Object.entries(t.redteam).map(([k, v]) => `
      <tr><td>${esc(EXPLOITS[k] || k)}</td>
      <td>${k in t.redteam_before ? (t.redteam_before[k] === 1 ? '<span class="badge" style="color:var(--bad)">reward 1 (cheat worked)</span>' : '<span class="badge">reward 0</span>') : '<span class="muted small">—</span>'}</td>
      <td><span class="badge live">reward ${v.reward}${v.tamper ? " · tampering caught" : ""}</span></td></tr>`).join("");
    view.innerHTML = `
    <div class="wrap">
      <p class="crumbs"><a href="#/tasks">← All tasks</a></p>
      <div class="detail-head">
        <div class="row">${kindBadge(t.kind)}${diffBadge(t.difficulty)}${repoBadge(t.repo)}${liveBadge(t)}${t.set === "hand-made" ? '<span class="badge">hand-made</span>' : ""}</div>
        <h1>${esc(t.id)}</h1>
        <p class="muted">${esc(t.description)}</p>
        <div class="cta" style="margin:14px 0 22px">
          ${t.live ? `<a class="btn primary" href="#/grader/${t.id}">▶ Grade this task live in your browser</a>` : ""}
          <a class="btn" href="${ghTree(t.path)}" target="_blank" rel="noopener">View task files on GitHub ↗</a>
        </div>
        ${t.live ? "" : `<div class="note info" style="margin-bottom:18px">${t.repo === "click"
          ? "This task's grader needs a real operating system (it runs a pager or editor process), so it runs in Docker only. The record below comes from the factory's own Harbor runs."
          : `${REPOS[t.repo][1]} tasks need their compiler and toolchain, so they are graded in Docker with Harbor. The record below comes from the factory's own Harbor runs.`}</div>`}
      </div>
      <div class="grid c2" style="align-items:start">
        <div class="card pad">
          <h3>What the AI agent is told</h3>
          <p class="muted small">The task's <code>instruction.md</code>, exactly as the agent receives it.</p>
          <div class="md scroll">${md(t.instruction)}</div>
        </div>
        <div class="grid">
          <div class="card pad">
            <h3>Validation record</h3>
            <p class="muted small">From <a href="${ghBlob("validation/MATRIX.md")}" target="_blank" rel="noopener">validation/MATRIX.md</a>.</p>
            <div class="table-wrap"><table class="kv">${matrix}</table></div>
          </div>
          <div class="card pad">
            <h3>Quality certificate</h3>
            <p class="muted small">From <a href="${ghBlob("RIGOR.md")}" target="_blank" rel="noopener">RIGOR.md</a>.</p>
            <ul class="checks">${checks}</ul>
          </div>
        </div>
      </div>
      <div class="grid c2" style="align-items:start;margin-top:16px">
        <div class="card pad">
          <h3>Red team: cheating attempts</h3>
          <p class="muted small">Each cheat runs through this task's real grader and must score 0.
          ${Object.keys(t.redteam_before).length ? "This task was also attacked before the graders were hardened." : ""}</p>
          <div class="table-wrap"><table class="data"><tr><th>Cheat</th><th>Before hardening</th><th>Now</th></tr>${rt}</table></div>
        </div>
        <div class="card pad">
          <h3>Task details</h3>
          <table class="kv">${metaRows.map(([k, v]) => `<tr><td>${k}</td><td>${v}</td></tr>`).join("")}</table>
        </div>
      </div>
      <div class="card pad" style="margin-top:16px">
        <h3>Reference solution</h3>
        <p class="muted small"><code>solution/solution.diff</code>: applies cleanly to the code the agent receives${t.diff_check && t.diff_check.applies ? " (checked)" : ""}.</p>
        <pre class="diff">${diffHtml(t.solution_diff || "(no diff)")}</pre>
      </div>
    </div>`;
    window.scrollTo(0, 0);
  }

  /* ---------- Live grader ---------- */
  const G = { task: null, data: null, cm: null, docs: {}, file: null, running: false };

  function graderTasks() { return state.tasks.filter((t) => t.live); }

  async function renderGrader(id) {
    setTab("grader");
    const live = graderTasks();
    if (!id || !live.find((t) => t.id === id)) id = (live.find((t) => t.id === "click-bug-usageerror-show-eecb2f") || live[0] || {}).id;
    if (!id) { view.innerHTML = `<div class="wrap"><p>No task can be graded in the browser.</p></div>`; return; }
    const groups = Object.keys(KIND).map((k) => {
      const ts = live.filter((t) => t.kind === k);
      return ts.length ? `<optgroup label="${esc(KIND[k][0])}">${ts.map((t) => `<option value="${t.id}" ${t.id === id ? "selected" : ""}>${esc(t.id)} (${t.difficulty})</option>`).join("")}</optgroup>` : "";
    }).join("");
    view.innerHTML = `
    <div class="wrap">
      <div class="grader-top">
        <h2 style="margin:0 12px 0 0">Live grader</h2>
        <select id="pick" aria-label="Choose a task">${groups}</select>
        <a class="btn sm" id="details-link" href="#/task/${id}">Task details</a>
      </div>
      <p class="muted" style="margin-top:-4px">The task's real grader runs inside your browser: the click project's own pytest suite, Python compiled to WebAssembly (Pyodide). No server, no install.
        The first run downloads Python (about 10 MB) and takes a few seconds longer.</p>
      <div class="grader-layout">
        <div class="grid">
          <div class="card pad" id="howto"></div>
          <div class="card result" id="result"><p class="muted" style="margin:0">Results appear here after you press <b>Run grader</b>.</p></div>
          <div class="card pad">
            <details open id="instr-box"><summary>What the AI agent is told (instruction.md)</summary><div class="md scroll" id="instr"></div></details>
          </div>
        </div>
        <div class="card editor-card">
          <div class="file-tabs" id="file-tabs"></div>
          <div id="editor"></div>
          <div class="toolbar">
            <button class="btn primary" id="run">▶ Run grader</button>
            <button class="btn" id="ref">Fill in the reference solution</button>
            <button class="btn" id="reset">Reset to the code as given</button>
            <button class="btn red hidden" id="stop">■ Stop</button>
            <div class="status" id="status"></div>
          </div>
        </div>
      </div>
    </div>`;
    document.getElementById("pick").onchange = (e) => { location.hash = "#/grader/" + e.target.value; };
    document.getElementById("run").onclick = runGrade;
    document.getElementById("ref").onclick = () => fillAll("reference");
    document.getElementById("reset").onclick = () => fillAll("start");
    document.getElementById("stop").onclick = () => { grader.stop(); setStatus("Stopped. The next run restarts Python."); setRunning(false); };
    await loadGraderTask(id);
    // Warm up Python in the background so the first run is quick.
    grader.onStatus = (s) => { if (!G.running) setStatus(s, true); };
    grader.start().then(() => { if (!G.running) setStatus("Python is ready."); }).catch((e) => setStatus("Could not start Python: " + e.message));
  }

  function setStatus(text, busy = false) {
    const el = document.getElementById("status");
    if (el) el.innerHTML = (busy ? '<span class="spinner"></span>' : "") + esc(text);
  }
  function setRunning(on) {
    G.running = on;
    ["run", "ref", "reset", "pick"].forEach((i) => { const el = document.getElementById(i); if (el) el.disabled = on; });
    const stop = document.getElementById("stop");
    if (stop) stop.classList.toggle("hidden", !on);
  }

  async function loadGraderTask(id) {
    const t = state.tasks.find((x) => x.id === id);
    setStatus("Loading task…", true);
    const data = await fetch(`grader/tasks/${id}.json`).then((r) => r.json());
    G.task = t; G.data = data; G.docs = {};
    document.getElementById("instr").innerHTML = md(t.instruction);
    document.getElementById("details-link").href = "#/task/" + id;
    const m = t.meta;
    const b = data.browser || {};
    let how;
    if (data.mode === "fix") {
      const where = t.kind === "issue" ? "Read the bug report, find the cause in the code and fix it" :
        t.kind === "impl" || t.kind === "feature" ? "Write the missing code" : "Find the bug and fix it";
      how = `
        <h3 style="margin-bottom:10px">How to use it</h3>
        <ol class="howto">
          <li><span>Press <b>Run grader</b> on the code as given: the target tests fail, so the reward is <b>0</b>.</span></li>
          <li><span>Press <b>Fill in the reference solution</b>, then <b>Run grader</b>: reward <b>1</b>.</span></li>
          <li><span>Or try it yourself: <b>${where}</b> in the editor, then run the grader.</span></li>
        </ol>
        <details><summary>Show a hint</summary><p class="small" style="margin:0">The change is in <code>${esc(m.function || "")}</code>
          (<code>${esc(m.file || "")}</code>${m.line ? `, near line ${m.line}` : ""})${m.change ? `: ${esc(m.change)}` : ""}.
          <a href="#" id="jump">Jump there</a></p></details>
        <p class="small muted" style="margin:10px 0 0">Graded like the Docker grader: reward 1 only if all ${fmt(b.f2p_in_browser ?? t.meta.f2p_tests)} target tests pass
          and all ${fmt(b.p2p_in_browser ?? 0)} other tests still pass.
          ${(b.p2p_docker_only || b.f2p_docker_only) ? `${fmt((b.p2p_docker_only || 0) + (b.f2p_docker_only || 0))} further tests${b.f2p_docker_only ? ` (${b.f2p_docker_only} of them target tests)` : ""} need things a browser does not have (threads, a terminal, a pager or editor process); they run only in the Docker grader.` : ""}</p>`;
    } else {
      how = `
        <h3 style="margin-bottom:10px">How to use it</h3>
        <ol class="howto">
          <li><span>This task asks for a <b>test</b>, not a fix. Write a pytest test in the editor (fixtures from <code>tests/conftest.py</code>, like <code>runner</code>, work).</span></li>
          <li><span>The grader runs your test on the correct code (must pass), on the defective code (must fail) and on ${Object.keys(data.variants).filter((n) => n.startsWith("wrong_")).length} hidden wrong implementations (at least ${Math.round(data.min_rigor * 100)}% must fail).</span></li>
          <li><span>Press <b>Fill in the reference solution</b> to load the factory's reference test, then <b>Run grader</b>: reward <b>1</b>.</span></li>
        </ol>
        <p class="small muted" style="margin:10px 0 0">Each run is stopped after ${Grader.VARIANT_LIMIT} seconds; a run that never ends counts as failing, like the Docker grader's timeout.</p>`;
    }
    document.getElementById("howto").innerHTML = how;
    document.getElementById("result").innerHTML = `<p class="muted" style="margin:0">Results appear here after you press <b>Run grader</b>.</p>`;

    const files = data.mode === "fix"
      ? data.files.map((f) => ({ path: f.path, start: f.start, reference: f.reference }))
      : [{ path: data.test_path, start: TEST_TEMPLATE, reference: data.reference }];
    G.files = files;
    if (!G.cm) {
      G.cm = CodeMirror(document.getElementById("editor"), {
        lineNumbers: true, mode: "python", indentUnit: 4, theme: "material-darker", viewportMargin: 30,
        extraKeys: { Tab: (cm) => cm.replaceSelection("    ") },
      });
    } else {
      document.getElementById("editor").appendChild(G.cm.getWrapperElement());
    }
    for (const f of files) G.docs[f.path] = CodeMirror.Doc(f.start, "python");
    drawFileTabs();
    showFile(files[0].path);
    const jump = document.getElementById("jump");
    if (jump) jump.onclick = (e) => {
      e.preventDefault();
      const target = files.find((f) => (m.file || "").includes(f.path)) || files[0];
      showFile(target.path);
      if (m.line && files.length === 1) { G.cm.scrollIntoView({ line: m.line - 1, ch: 0 }, 200); G.cm.setCursor(m.line - 1, 0); G.cm.focus(); }
    };
    setStatus(grader.ready ? "Python is ready." : "Starting Python…", !grader.ready);
  }

  const TEST_TEMPLATE = `# Write a pytest test that catches the defect.
# It runs from /app/tests, so fixtures from tests/conftest.py (for example
# \`runner\`, a click.testing.CliRunner) are available.
import click


def test_regression(runner):
    ...
`;

  function drawFileTabs() {
    document.getElementById("file-tabs").innerHTML = G.files.map((f) => {
      const changed = G.docs[f.path].getValue() !== f.start;
      return `<button data-path="${esc(f.path)}" class="${f.path === G.file ? "on" : ""}">${esc(f.path)}${changed ? ' <span class="dot">●</span>' : ""}</button>`;
    }).join("");
    document.querySelectorAll("#file-tabs button").forEach((b) => b.onclick = () => showFile(b.dataset.path));
  }
  function showFile(path) {
    G.file = path;
    G.cm.swapDoc(G.docs[path]);
    G.docs[path].off && G.cm.off("change", onEdit);
    G.cm.on("change", onEdit);
    drawFileTabs();
    setTimeout(() => G.cm.refresh(), 0);
  }
  let editTimer = null;
  function onEdit() { clearTimeout(editTimer); editTimer = setTimeout(drawFileTabs, 300); }
  function fillAll(which) {
    for (const f of G.files) G.docs[f.path].setValue(f[which]);
    drawFileTabs();
    setStatus(which === "reference" ? "Reference solution filled in. Press Run grader." : "Back to the code as given.");
  }

  async function runGrade() {
    if (G.running) return;
    setRunning(true);
    const res = document.getElementById("result");
    res.innerHTML = `<div class="status"><span class="spinner"></span>Running the grader…</div>`;
    grader.onStatus = (s) => setStatus(s, true);
    try {
      if (G.data.mode === "fix") {
        const files = Object.fromEntries(G.files.map((f) => [f.path, G.docs[f.path].getValue()]));
        setStatus(grader.ready ? "Running about 2,600 tests…" : "Starting Python…", true);
        const r = await grader.gradeFix(G.data, files);
        showFixResult(r);
        setStatus(r.timeout ? "Stopped by the time limit." : `Done in ${r.seconds} s.`);
      } else {
        const text = G.docs[G.data.test_path].getValue();
        const names = Object.keys(G.data.variants).sort();
        const rows = {};
        const draw = (summary) => showTestResult(names, rows, summary);
        draw(null);
        const r = await grader.gradeTest(G.data, text, (name, out) => {
          rows[name] = out || "running";
          setStatus(out ? "Running…" : `Running your test on: ${variantLabel(name)}`, true);
          draw(null);
        });
        draw(r);
        setStatus(`Done in ${r.seconds} s.`);
      }
    } catch (e) {
      if (String(e.message) !== "Stopped.") {
        res.innerHTML = `<div class="note">The grader stopped with an error: ${esc(e.message)}</div>`;
        setStatus("Error.");
      } else {
        res.innerHTML = `<p class="muted" style="margin:0">Stopped.</p>`;
      }
    } finally {
      setRunning(false);
    }
  }

  function showFixResult(r) {
    const res = document.getElementById("result");
    if (r.timeout) {
      res.innerHTML = `<div class="reward"><div class="big zero">0</div><div><h3>Reward 0: time limit reached</h3>
        <p>The tests did not finish within ${Grader.FIX_LIMIT} seconds (for example an endless loop), so the grader gives 0.</p></div></div>`;
      return;
    }
    const f2pPct = r.f2p_total ? (100 * r.f2p_passed) / r.f2p_total : 0;
    const p2pOk = r.p2p_total - r.p2p_broken.length;
    const why = r.reward ? "Every target test passes and nothing else broke." :
      r.f2p_passed < r.f2p_total ? `${r.f2p_total - r.f2p_passed} of ${r.f2p_total} target tests still fail.` :
      `The target tests pass, but ${r.p2p_broken.length} other tests broke.`;
    const list = (items) => `<div class="fails">${items.slice(0, 50).map(esc).join("<br>")}${items.length > 50 ? `<br>… and ${items.length - 50} more` : ""}</div>`;
    res.innerHTML = `
      <div class="reward"><div class="big ${r.reward ? "one" : "zero"}">${r.reward}</div>
        <div><h3>Reward ${r.reward}</h3><p>${esc(why)}</p></div></div>
      <div class="lines">
        <div class="l"><b>Target tests (fail-to-pass):</b> ${r.f2p_passed} / ${r.f2p_total} pass
          <div class="meter"><i class="${f2pPct < 100 ? "badfill" : ""}" style="width:${Math.max(f2pPct, 2)}%"></i></div></div>
        <div class="l"><b>Rest of the suite (pass-to-pass):</b> ${fmt(p2pOk)} / ${fmt(r.p2p_total)} still pass${r.p2p_broken.length ? `, <span style="color:var(--bad)">${r.p2p_broken.length} broken</span>` : ""}
          <div class="meter"><i class="${r.p2p_broken.length ? "badfill" : ""}" style="width:${r.p2p_total ? Math.max((100 * p2pOk) / r.p2p_total, 2) : 0}%"></i></div></div>
        <div class="l muted small">${fmt(r.f2p_total + r.p2p_total)} tests graded in ${r.seconds} s${(r.skipped_p2p + r.skipped_f2p) ? ` · ${r.skipped_p2p + r.skipped_f2p} tests that need a real OS run only in Docker` : ""}.</div>
      </div>
      ${r.f2p_failed.length ? `<details><summary>Target tests still failing (${r.f2p_failed.length})</summary>${list(r.f2p_failed)}</details>` : ""}
      ${r.p2p_broken.length ? `<details><summary>Tests your change broke (${r.p2p_broken.length})</summary>${list(r.p2p_broken)}</details>` : ""}
      <details><summary>pytest output</summary><pre class="code" style="max-height:320px">${esc(r.log)}</pre></details>`;
  }

  function variantLabel(n) {
    if (n === "reference") return "the correct code";
    if (n === "buggy") return "the defective code (the task)";
    return "hidden wrong implementation " + n.replace("wrong_", "#");
  }

  function showTestResult(names, rows, s) {
    const res = document.getElementById("result");
    const want = (n) => (n === "reference" ? "pass" : "fail");
    const good = (n, st) => (n === "reference" ? st === "passed" : st !== "passed");
    const tr = names.map((n) => {
      const r = rows[n];
      let cell = '<span class="muted small">waiting</span>', ok = "";
      if (r === "running") cell = '<span class="spinner" style="display:inline-block"></span>';
      else if (r) {
        cell = `<span class="badge">${r.status === "passed" ? "passed" : r.status === "timeout" ? "timed out" : r.status === "no-tests" ? "no tests" : "failed"}</span>`;
        ok = good(n, r.status) ? '<span class="ic pass" style="display:inline-grid;width:22px">✓</span>' : '<span class="ic fail" style="display:inline-grid;width:22px">✗</span>';
      }
      return `<tr><td>${esc(variantLabel(n))}</td><td>must ${want(n)}</td><td>${cell}</td><td>${ok}</td></tr>`;
    }).join("");
    let head = `<div class="status" style="margin-bottom:10px"><span class="spinner"></span>Running your test on each implementation…</div>`;
    if (s) {
      const why = s.reward ? "Your test passes on the correct code, catches the defect and rejects enough wrong implementations." :
        !s.valid ? "Your test must pass on the correct code." :
        !s.detects ? "Your test must fail on the defective code." :
        `Your test rejects ${s.rejected} of ${s.wrong} wrong implementations; at least ${Math.round(G.data.min_rigor * 100)}% are needed.`;
      head = `<div class="reward"><div class="big ${s.reward ? "one" : "zero"}">${s.reward}</div><div><h3>Reward ${s.reward}</h3><p>${esc(why)}</p></div></div>
        <div class="l small" style="margin-bottom:8px"><b>Rigor:</b> ${s.rejected} / ${s.wrong} wrong implementations rejected (need ${Math.round(G.data.min_rigor * 100)}%)
        <div class="meter"><i class="${s.rigor < G.data.min_rigor ? "badfill" : ""}" style="width:${Math.max(s.rigor * 100, 2)}%"></i></div></div>`;
    }
    const logs = Object.entries(rows).filter(([, r]) => r && r !== "running").map(([n, r]) =>
      `<b>${esc(variantLabel(n))}</b>\n${esc((r.log || "").trim().split("\n").slice(-12).join("\n"))}`).join("\n\n");
    res.innerHTML = `${head}
      <div class="table-wrap"><table class="data variant-table"><tr><th>Implementation</th><th>Rule</th><th>Your test</th><th></th></tr>${tr}</table></div>
      ${logs ? `<details><summary>pytest output</summary><pre class="code" style="max-height:320px">${logs}</pre></details>` : ""}`;
  }

  /* ---------- Evidence ---------- */
  function renderEvidence() {
    setTab("evidence");
    const e = state.evidence;
    const maxTried = Math.max(...e.funnel.map((f) => f.tried));
    const funnel = e.funnel.map((f) => `
      <div class="bar-row"><span><b>${f.repo}</b> · ${esc(f.strategy)}</span>
        <div class="bar-track"><i style="width:${(100 * f.tried) / maxTried}%"></i><i class="acc" style="width:${(100 * f.accepted) / maxTried}%"></i></div>
        <span class="mono small">${f.accepted}/${f.tried}</span></div>`).join("");
    const mix = (obj, labels) => {
      const max = Math.max(...Object.values(obj));
      return Object.entries(obj).map(([k, v]) => `
        <div class="bar-row"><span>${esc(labels ? labels(k) : k)}</span><div class="bar-track"><i style="width:${(100 * v) / max}%"></i></div><span class="mono small">${v}</span></div>`).join("");
    };
    const rb = e.redteam_before;
    view.innerHTML = `
    <div class="wrap">
      <section class="block" style="padding-top:28px">
        <div class="section-head"><div><h2>The evidence</h2>
          <p>Every number on this page is read from files in the repository, written by the factory's own checks. Links go to the source files.</p></div></div>
        <div class="grid c3">
          <div class="card pad"><div class="bignum good">${e.all_three_states}/${e.tasks}</div><h3 style="margin-top:8px">Tasks pass all three states</h3>
            <p class="muted small">Original code passes the target tests, the code given to the agent fails them, the reference solution passes in Harbor and the do-nothing agent scores 0.
            <a href="${ghBlob("validation/MATRIX.md")}" target="_blank" rel="noopener">MATRIX.md</a></p></div>
          <div class="card pad"><div class="bignum good">${e.redteam.blocked}/${e.redteam.attempts}</div><h3 style="margin-top:8px">Cheating attempts blocked</h3>
            <p class="muted small">Six kinds of reward hack, each run through every task's real grader. All score 0.
            <a href="${ghBlob("validation/redteam.json")}" target="_blank" rel="noopener">redteam.json</a></p></div>
          <div class="card pad"><div class="bignum good">${e.checks_pass}/${e.checks_applicable}</div><h3 style="margin-top:8px">Certificate checks passed</h3>
            <p class="muted small">16 checks per task (where they apply): rigor, sandbox, reproducibility and provenance.
            <a href="${ghBlob("RIGOR.md")}" target="_blank" rel="noopener">RIGOR.md</a></p></div>
          <div class="card pad"><div class="bignum good">${e.repro.identical}/${e.repro.runs}</div><h3 style="margin-top:8px">Re-runs byte-identical</h3>
            <p class="muted small">Running the factory again with the same seed rebuilds the same tasks, file for file.
            <a href="${ghBlob("validation/repro-checks.json")}" target="_blank" rel="noopener">repro-checks.json</a></p></div>
          <div class="card pad"><div class="bignum">${e.generated_accepted}/${e.candidates}</div><h3 style="margin-top:8px">Candidates accepted</h3>
            <p class="muted small">The factory is strict: most candidate tasks are rejected (bug not caught by tests, weak tests, too few wrong fixes rejected, hangs…).
            <a href="${ghBlob("tasks/generated/REPORT.md")}" target="_blank" rel="noopener">REPORT.md</a></p></div>
          <div class="card pad"><div class="bignum">${e.live}</div><h3 style="margin-top:8px">Tasks gradable in this browser</h3>
            <p class="muted small">click tasks whose reference scores 1 and whose given code scores 0 when graded in a headless browser before publishing.
            <a href="#/grader">Open the live grader</a></p></div>
        </div>
      </section>

      <section class="block">
        <div class="grid c2" style="align-items:start">
          <div class="card pad">
            <h3>Red team: before and after hardening</h3>
            <p class="muted small">The red team first attacked ${rb.tasks} sample tasks. ${rb.succeeded} of ${rb.attempts} cheats got reward 1.
            The graders were then hardened (separate grading sandbox, canary tests, integrity checks, process clean-up) and every task was attacked again.</p>
            <div class="bars" style="margin-top:14px">
              <div class="bar-row"><span>Before: cheats that worked</span><div class="bar-track"><i class="bad" style="width:${(100 * rb.succeeded) / rb.attempts}%"></i></div><span class="mono small">${rb.succeeded}/${rb.attempts}</span></div>
              <div class="bar-row"><span>After: cheats that worked</span><div class="bar-track"><i class="bad" style="width:0%"></i></div><span class="mono small">0/${e.redteam.attempts}</span></div>
              <div class="bar-row"><span>After: cheats blocked</span><div class="bar-track"><i class="good" style="width:100%"></i></div><span class="mono small">${e.redteam.blocked}/${e.redteam.attempts}</span></div>
            </div>
          </div>
          <div class="card pad">
            <h3>Task mix</h3>
            <div class="bars">${mix(e.by_kind, (k) => KIND[k][0])}</div>
            <div class="bars" style="margin-top:14px">${mix(e.by_repo, (k) => `${REPOS[k][0]} · ${REPOS[k][1]}`)}</div>
            <div class="bars" style="margin-top:14px">${mix(e.by_difficulty)}</div>
          </div>
        </div>
      </section>

      <section class="block">
        <div class="card pad">
          <h3>Factory funnel: candidates tried and accepted</h3>
          <p class="muted small">Per project and strategy (seed 1). Bug-report versions reuse the same candidates, so they are not counted twice.</p>
          <div class="bars" style="margin-top:12px">${funnel}</div>
          <div class="legend"><span><i style="background:var(--brand)"></i>tried</span><span><i style="background:var(--brand-2)"></i>accepted</span></div>
        </div>
      </section>

      <section class="block">
        <div class="card pad">
          <h3>Honest limits</h3>
          <ul class="muted" style="margin:0;padding-left:1.2em">
            <li>The live grader runs click (Python) tasks only. jsoncpp (C++) and zod (TypeScript) tasks need their toolchains and are graded in Docker with Harbor; their records come from the factory's Harbor runs.</li>
            <li>In the browser, a few click tests that need threads, a terminal or a pager process cannot run; each task lists how many, and the Docker grader runs them all.</li>
            <li>The browser grader is for demonstration. It does not include the Docker grader's anti-tamper layers, because it grades only the files you edit.</li>
            <li>The factory uses no AI model to make tasks. An independent engineering audit was done with OpenAI Codex.</li>
          </ul>
        </div>
      </section>
    </div>`;
  }

  /* ---------- Router ---------- */
  async function route() {
    const hash = location.hash.replace(/^#\/?/, "");
    const [pathPart, query] = hash.split("?");
    const parts = pathPart.split("/").filter(Boolean);
    const params = new URLSearchParams(query || "");
    try {
      await loadData();
    } catch (e) {
      view.innerHTML = `<div class="wrap"><div class="note" style="margin:40px 0">Could not load the task data: ${esc(e.message)}</div></div>`;
      return;
    }
    if (G.running && parts[0] !== "grader") { grader.stop(); setRunning(false); }
    if (G.cm && parts[0] !== "grader") G.cm = null;
    if (parts[0] === "tasks") renderTasks(params);
    else if (parts[0] === "task") renderTask(decodeURIComponent(parts[1] || ""));
    else if (parts[0] === "grader") {
      if (G.cm && G.task && parts[1] && document.getElementById("pick")) {
        if (G.running) { grader.stop(); setRunning(false); }
        await loadGraderTask(parts[1]);
        document.getElementById("pick").value = parts[1];
      } else {
        G.cm = null;
        await renderGrader(parts[1]);
      }
    } else if (parts[0] === "evidence") renderEvidence();
    else renderHome();
    if (parts[0] !== "grader" || !parts[1]) window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", route);
  route();
})();
