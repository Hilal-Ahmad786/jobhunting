// Auto-search: at the times set in the app, opens the planned search pages in background tabs, reads the job
// links, sends them to the app and closes the tabs. The app owns the plan; this only executes it.
// It never clicks, types, logs in or solves anything, and stops a site for 24h the moment it asks for verification.
importScripts("scheduler.js");
const S = self.JHSched;
let running = false;

const sleepRaw = (ms) => new Promise((r) => setTimeout(r, ms));
// Service workers are stopped after ~30s idle; touching an extension API every 20s keeps a long run alive.
async function sleep(ms) {
  const end = Date.now() + ms;
  while (Date.now() < end) {
    await sleepRaw(Math.min(20000, end - Date.now()));
    await chrome.runtime.getPlatformInfo();
  }
}

async function settings() {
  return chrome.storage.local.get({ token: "", port: 8765 });
}
async function api(path, options = {}) {
  const { token, port } = await settings();
  if (!token) throw new Error("no token");
  const res = await fetch(`http://127.0.0.1:${port}${path}`, {
    ...options, headers: { "X-JH-Token": token, "Content-Type": "application/json" },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || String(res.status));
  return body;
}
async function log(msg) {
  const { log: entries } = await chrome.storage.local.get({ log: [] });
  entries.unshift({ ts: Date.now(), msg });
  await chrome.storage.local.set({ log: entries.slice(0, 40) });
}
async function event(type, site = "", detail = "", keyword = "") {
  try { await api("/api/event", { method: "POST", body: JSON.stringify({ type, site, detail, keyword }) }); } catch (e) { /* app closed */ }
}

async function fetchPlan() {
  try {
    const plan = await api("/api/plan");
    await chrome.storage.local.set({ plan, planAt: Date.now() });
    return plan;
  } catch (e) {
    const { plan } = await chrome.storage.local.get({ plan: null });
    return plan;           // app closed: fall back to the last plan we saw
  }
}

async function scheduleAlarms() {
  const plan = await fetchPlan();
  await chrome.alarms.clearAll();
  chrome.alarms.create("jh-sync", { delayInMinutes: 30, periodInMinutes: 360 });
  if (!plan || !plan.enabled) return;
  for (const t of plan.times || []) {
    const when = S.nextRun(t, Date.now());
    if (when) chrome.alarms.create("jh-run-" + t, { when, periodInMinutes: 1440 });
  }
}

const originsFor = (domains) => domains.map((d) => `https://*.${d}/*`);

function waitComplete(tabId, timeoutMs) {
  return new Promise((resolve) => {
    const timer = setTimeout(() => { chrome.tabs.onUpdated.removeListener(listener); resolve(false); }, timeoutMs);
    function listener(id, info) {
      if (id === tabId && info.status === "complete") {
        clearTimeout(timer); chrome.tabs.onUpdated.removeListener(listener); resolve(true);
      }
    }
    chrome.tabs.onUpdated.addListener(listener);
  });
}

async function visit(v) {
  const tab = await chrome.tabs.create({ url: v.url, active: false });
  try {
    await waitComplete(tab.id, 45000);
    await sleep(6000);                                    // let the page settle
    const [{ result: info }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => ({ url: location.href, title: document.title, text: (document.body ? document.body.innerText : "").slice(0, 2500) }),
    });
    const blocked = S.detectBlock(info);
    if (blocked) return { blocked, jobs: [] };
    for (let i = 0; i < 4; i++) {                         // scroll like a reader so lazy results load
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => window.scrollBy(0, Math.round(window.innerHeight * 0.8)) });
      await sleep(1500);
    }
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["sites.js", "extract.js"] });
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => window.__jhExtract() });
    return { jobs: result.jobs, page: result.page };
  } finally {
    try { await chrome.tabs.remove(tab.id); } catch (e) { /* already closed */ }
  }
}

async function runPlan(trigger, opts = {}) {
  if (running) return { skipped: "already running" };
  running = true;
  let loads = 0, jobs = 0;
  try {
    const plan = await fetchPlan();
    if (!plan) { await log("No plan yet (is the app open and the token saved?)"); return { error: "no plan" }; }
    if (!plan.enabled && trigger === "alarm") { await log("Auto-search is off in the app"); return { skipped: "disabled" }; }
    await event("run_started");
    const state = await chrome.storage.local.get({ counts: {}, blocked: {} });
    for (const [site, visits] of Object.entries(S.groupBySite(plan.visits))) {
      if (S.isBlocked(state.blocked, site, Date.now())) { await log(`${site}: paused (asked for verification earlier)`); continue; }
      const ok = await chrome.permissions.contains({ origins: originsFor(visits[0].domains) });
      if (!ok) { await log(`${site}: no permission yet (Options → Allow sites)`); continue; }
      const cap = (plan.caps || {})[site] || 4;
      for (const v of opts.limitOne ? visits.slice(0, 1) : visits) {
        if (!S.canLoad(state.counts, site, cap, Date.now()).ok) { await log(`${site}: daily limit (${cap}) reached`); break; }
        if (loads > 0) await sleep(S.pickGap(plan.gap_seconds));
        S.bumpCount(state.counts, site, Date.now());
        await chrome.storage.local.set({ counts: state.counts });
        let res;
        try { res = await visit(v); } catch (e) { await log(`${site} "${v.keyword}": error ${e.message}`); continue; }
        loads++;
        if (res.blocked) {
          state.blocked[site] = S.blockUntil(Date.now(), 24);
          await chrome.storage.local.set({ blocked: state.blocked });
          await log(`${site}: ${res.blocked} – stopped, paused 24h`);
          await event("blocked", v.name, res.blocked, v.keyword);
          break;                                           // never push on after a challenge
        }
        jobs += res.jobs.length;
        await log(`${v.name} "${v.keyword}": ${res.jobs.length} jobs`);
        if (res.jobs.length) {
          try {
            await api("/api/jobs", { method: "POST", body: JSON.stringify({
              jobs: res.jobs, pageUrl: res.page.url, pageTitle: res.page.title, auto: true, site: v.name, keyword: v.keyword }) });
          } catch (e) { await log(`Couldn't send to the app: ${e.message}`); }
        }
      }
    }
    await event("run_finished", "", `${loads} pages, ${jobs} jobs`);
    return { loads, jobs };
  } finally {
    running = false;
  }
}

chrome.runtime.onInstalled.addListener(scheduleAlarms);
chrome.runtime.onStartup.addListener(scheduleAlarms);
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === "jh-sync") scheduleAlarms();
  else if (alarm.name.startsWith("jh-run")) runPlan("alarm");
});
chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (msg && msg.cmd === "runNow") { runPlan("manual", { limitOne: !!msg.limitOne }).then(reply); return true; }
  if (msg && msg.cmd === "resync") { scheduleAlarms().then(() => reply({ ok: true })); return true; }
  return false;
});
