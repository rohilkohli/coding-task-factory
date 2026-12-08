/* Talks to the Python web worker and applies the task's grading rules. */
class Grader {
  constructor(base) {
    this.base = base;
    this.worker = null;
    this.ready = null;
    this.pending = new Map();
    this.seq = 0;
    this.onStatus = () => {};
  }

  start() {
    if (this.ready) return this.ready;
    this.worker = new Worker(new URL("js/worker.js", this.base));
    this.ready = new Promise((resolve, reject) => {
      this.worker.onmessage = (e) => {
        const m = e.data;
        if (m.type === "status") this.onStatus(m.text);
        else if (m.type === "ready") resolve();
        else if (m.type === "result" || m.type === "error") {
          const p = this.pending.get(m.id);
          if (!p) return;
          this.pending.delete(m.id);
          if (m.type === "result") p.resolve(m.result);
          else p.reject(new Error(m.text));
        }
      };
      this.worker.onerror = (e) => reject(new Error(e.message || "The Python worker failed to start."));
    });
    this.ready.catch(() => this.stop());
    this.worker.postMessage({ type: "init", base: this.base });
    return this.ready;
  }

  stop() {
    if (this.worker) this.worker.terminate();
    for (const p of this.pending.values()) p.reject(new Error("Stopped."));
    this.pending.clear();
    this.worker = null;
    this.ready = null;
  }

  call(msg) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ ...msg, id });
    });
  }

  /* Like call(), but a run that takes longer than `seconds` is stopped (as the
     Docker grader does with its timeout) and the Python worker is restarted. */
  async callWithLimit(msg, seconds) {
    let timer;
    const limit = new Promise((resolve) => { timer = setTimeout(() => resolve("timeout"), seconds * 1000); });
    const run = this.call(msg);
    run.catch(() => {});  // a run stopped by the limit rejects later; that is expected
    const r = await Promise.race([run, limit]);
    clearTimeout(timer);
    if (r !== "timeout") return r;
    this.stop();
    await this.start();
    return null;
  }

  /* Fix-the-code task: files = {path: text}. Same rule as tests/grade.py. */
  async gradeFix(task, files) {
    await this.start();
    const r = await this.callWithLimit({
      type: "fix", files, f2p: task.f2p, p2p: task.p2p,
      hidden: task.hidden_tests || {}, skip: (task.browser && task.browser.skip) || [],
    }, Grader.FIX_LIMIT);
    return r || { reward: 0, timeout: true, seconds: Grader.FIX_LIMIT };
  }

  /* Test-writing task. Same rule as tests/run_variants.py. */
  async gradeTest(task, testText, onVariant = () => {}) {
    await this.start();
    const names = Object.keys(task.variants).sort();
    const status = {};
    const t0 = performance.now();
    for (const name of names) {
      onVariant(name, null);
      const r = (await this.callWithLimit({ type: "variant", test: testText, files: task.variants[name] }, Grader.VARIANT_LIMIT))
        || { status: "timeout", seconds: Grader.VARIANT_LIMIT, log: "Stopped after " + Grader.VARIANT_LIMIT + " s (counts as a failing run, as in the Docker grader)." };
      status[name] = r;
      onVariant(name, r);
    }
    const wrong = names.filter((n) => n.startsWith("wrong_"));
    const rejected = wrong.filter((n) => status[n].status !== "passed").length;
    const valid = status.reference && status.reference.status === "passed";
    const detects = status.buggy && ["failed", "timeout"].includes(status.buggy.status);
    const rigor = wrong.length ? rejected / wrong.length : 0;
    return {
      reward: valid && detects && rigor >= task.min_rigor ? 1 : 0,
      valid, detects, rigor, rejected, wrong: wrong.length, status,
      seconds: Math.round((performance.now() - t0) / 100) / 10,
    };
  }
}
Grader.FIX_LIMIT = 240;     // seconds; the Docker grader allows 300
Grader.VARIANT_LIMIT = 30;  // seconds per implementation; an endless loop counts as a failing run
window.Grader = Grader;
