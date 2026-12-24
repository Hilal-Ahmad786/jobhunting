// Runs browser_extension/background.js against a stubbed `chrome` and a virtual clock.
// usage: node run_background.js <plan.json> <scenario>   -> prints a JSON report
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const [planFile, scenario] = process.argv.slice(2);
const plan = JSON.parse(fs.readFileSync(planFile, "utf8"));
const extDir = path.join(__dirname, "..", "..", "browser_extension");

let clock = Date.UTC(2026, 11, 25, 9, 0, 0);
const store = { token: "t", port: 8765 };
const posts = [], events = [], logs = [], opened = [];
const listeners = { alarm: [], message: [] };

const chrome = {
  runtime: { getPlatformInfo: async () => ({}), onInstalled: { addListener() {} }, onStartup: { addListener() {} },
    onMessage: { addListener: (f) => listeners.message.push(f) } },
  alarms: { clearAll: async () => {}, create() {}, onAlarm: { addListener: (f) => listeners.alarm.push(f) } },
  storage: { local: {
    get: async (defaults) => { const out = { ...defaults }; for (const k of Object.keys(defaults)) if (k in store) out[k] = JSON.parse(JSON.stringify(store[k])); return out; },
    set: async (obj) => { Object.assign(store, JSON.parse(JSON.stringify(obj))); } } },
  permissions: { contains: async () => true },
  tabs: { create: async ({ url }) => { opened.push(url); return { id: opened.length }; }, remove: async () => {},
    onUpdated: { addListener(f) { setTimeout(() => f(opened.length, { status: "complete" }), 1); }, removeListener() {} } },
  scripting: { executeScript: async ({ func, files }) => {
    if (files) return [{ result: null }];
    const src = String(func);
    if (src.includes("location.href")) return [{ result: { url: pageUrl(), title: scenario === "captcha" ? "Security check" : "Jobs",
      text: scenario === "captcha" ? "Please verify you are human (captcha)" : "results" } }];
    if (src.includes("__jhExtract")) return [{ result: { page: { url: pageUrl(), title: "t" },
      jobs: [{ title: "Civil Engineer", url: "https://www.kariyer.net/is-ilani/" + opened.length, company: "Acme" }] } }];
    return [{ result: null }];
  } },
};
const pageUrl = () => opened[opened.length - 1] || "https://www.kariyer.net/";

const sandbox = {
  chrome, console, JSON, Math, Promise, URL, Object, Array, String, Number, Error,
  Date: class extends Date { static now() { return clock; } constructor(...a) { super(...(a.length ? a : [clock])); } },
  setTimeout: (fn, ms) => { clock += ms || 0; return setImmediate(fn); }, clearTimeout: clearImmediate,
  fetch: async (url, opts = {}) => {
    const route = new URL(url).pathname;
    if (route === "/api/plan") return { ok: true, status: 200, json: async () => ({ ok: true, ...plan }) };
    const body = JSON.parse(opts.body || "{}");
    (route === "/api/event" ? events : posts).push(body);
    return { ok: true, status: 200, json: async () => ({ ok: true }) };
  },
};
sandbox.self = sandbox;
sandbox.globalThis = sandbox;
sandbox.originsFor = undefined;
vm.createContext(sandbox);
sandbox.importScripts = (f) => vm.runInContext(fs.readFileSync(path.join(extDir, f), "utf8"), sandbox);
vm.runInContext(fs.readFileSync(path.join(extDir, "background.js"), "utf8"), sandbox);

(async () => {
  const run = (trigger) => new Promise((resolve) => {
    const handler = listeners.message[0];
    handler({ cmd: "runNow", limitOne: false }, null, resolve);
  });
  const alarm = (name) => listeners.alarm[0]({ name });
  if (scenario === "alarm") {            // a scheduled alarm firing
    alarm("jh-run-09:00");
    for (let i = 0; i < 200; i++) await new Promise((r) => setImmediate(r));
    console.log(JSON.stringify({ opened, posts: posts.length, events: events.map((e) => e.type) }));
    return;
  }
  const first = await run();
  const second = scenario === "captcha" ? await run() : null;
  const report = { first, second, opened, posts: posts.length, post: posts[0] || null, events: events.map((e) => e.type),
    blocked: Object.keys(store.blocked || {}), counts: store.counts || {} };
  console.log(JSON.stringify(report));
})().catch((e) => { console.log(JSON.stringify({ crash: String(e && e.stack || e) })); });
