/* Web worker that runs Python (Pyodide) and the task's real pytest suite. */
importScripts("https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js");

const WHEELS = [
  "iniconfig-2.3.1-py3-none-any.whl",
  "packaging-26.4-py3-none-any.whl",
  "pluggy-1.7.0-py3-none-any.whl",
  "pygments-2.21.0-py3-none-any.whl",
  "pytest-8.4.1-py3-none-any.whl",
];

let py = null;
let runner = null;

const toJs = (x) => x.toJs({ dict_converter: Object.fromEntries });
const status = (text) => postMessage({ type: "status", text });

async function init(base) {
  status("Downloading Python for the browser…");
  py = await loadPyodide();
  status("Installing pytest 8.4.1…");
  await py.loadPackage("micropip");
  const micropip = py.pyimport("micropip");
  await micropip.install(WHEELS.map((w) => new URL("grader/wheels/" + w, base).href), { deps: false });
  status("Unpacking click and its 2,600-test suite…");
  const archive = await (await fetch(new URL("grader/click-upstream.tar.gz", base))).arrayBuffer();
  py.FS.writeFile("/tmp/click-upstream.tar.gz", new Uint8Array(archive));
  py.FS.mkdirTree("/grader");
  for (const f of ["runner.py", "codeops.py", "factory_live.py"]) {
    py.FS.writeFile("/grader/" + f, await (await fetch(new URL("py/" + f, base))).text());
  }
  py.runPython("import sys; sys.path.insert(0, '/grader'); import runner; runner.setup('/tmp/click-upstream.tar.gz')");
  runner = py.pyimport("runner");
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === "init") {
      await init(m.base);
      postMessage({ type: "ready" });
    } else if (m.type === "fix") {
      status("Running the tests…");
      const r = runner.grade_fix(py.toPy(m.files), py.toPy(m.f2p), py.toPy(m.p2p), py.toPy(m.hidden), py.toPy(m.skip));
      postMessage({ type: "result", id: m.id, result: toJs(r) });
      r.destroy();
    } else if (m.type === "call") {
      // Call a function of a Python module in /grader (used by the live factory).
      const fn = py.pyimport(m.module)[m.fn];
      const r = fn(...m.args.map((a) => (a !== null && typeof a === "object" ? py.toPy(a) : a)));
      const out = r && typeof r.toJs === "function" ? toJs(r) : r;
      if (r && typeof r.destroy === "function") r.destroy();
      postMessage({ type: "result", id: m.id, result: out });
    } else if (m.type === "variant") {
      const r = runner.run_variant(m.test, py.toPy(m.files));
      postMessage({ type: "result", id: m.id, result: toJs(r) });
      r.destroy();
    }
  } catch (err) {
    postMessage({ type: "error", id: m.id, text: String(err && err.message ? err.message : err) });
  }
};
