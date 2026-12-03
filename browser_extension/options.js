const $ = (id) => document.getElementById(id);
const originsFor = (domains) => domains.map((d) => `https://*.${d}/*`);

async function settings() { return chrome.storage.local.get({ token: "", port: 8765 }); }

async function loadPlan() {
  const { token, port } = await settings();
  if (!token) return { error: "No token saved. Open the extension popup → Connection settings." };
  try {
    const res = await fetch(`http://127.0.0.1:${port}/api/plan`, { headers: { "X-JH-Token": token } });
    if (!res.ok) throw new Error(String(res.status));
    const plan = await res.json();
    await chrome.storage.local.set({ plan });
    return plan;
  } catch (e) {
    const { plan } = await chrome.storage.local.get({ plan: null });
    return plan ? { ...plan, cached: true } : { error: "Can't reach the app. Is Job Hunter running?" };
  }
}

async function render() {
  const plan = await loadPlan();
  if (plan.error) { $("plan").innerHTML = `<span class="bad">${plan.error}</span>`; return; }
  const kws = [...new Set(plan.visits.map((v) => v.keyword))];
  const sites = {};
  plan.visits.forEach((v) => { sites[v.site] = sites[v.site] || { name: v.name, domains: v.domains, n: 0 }; sites[v.site].n++; });
  $("plan").innerHTML = `<div>${plan.enabled ? '<span class="ok">On</span>' : '<span class="warn">Off</span>'} – runs at ${plan.times.join(", ")}${plan.cached ? " (app closed: showing last plan)" : ""}</div>
    <div class="sub">${plan.visits.length} page loads per run – keywords: ${kws.join(", ") || "none"}</div>`;
  $("sites").replaceChildren();
  for (const [key, s] of Object.entries(sites)) {
    const has = await chrome.permissions.contains({ origins: originsFor(s.domains) });
    const row = document.createElement("div");
    row.className = "card row";
    row.innerHTML = `<div><b>${s.name}</b> <span class="sub">${s.n} per run, max ${plan.caps[key]}/day</span></div>`;
    const status = document.createElement("span");
    if (has) { status.className = "ok"; status.textContent = "Allowed"; row.append(status); }
    else {
      const b = document.createElement("button");
      b.textContent = "Allow";
      b.addEventListener("click", async () => { await chrome.permissions.request({ origins: originsFor(s.domains) }); render(); });
      row.append(b);
    }
    $("sites").append(row);
  }
  chrome.runtime.sendMessage({ cmd: "resync" });
}

async function renderLog() {
  const { log } = await chrome.storage.local.get({ log: [] });
  $("log").textContent = log.length ? log.map((e) => `${new Date(e.ts).toLocaleString()}  ${e.msg}`).join("\n") : "Nothing yet.";
}

async function run(limitOne) {
  $("runstate").textContent = "Running… pages open in background tabs and close by themselves. This takes a few minutes.";
  const r = await chrome.runtime.sendMessage({ cmd: "runNow", limitOne });
  $("runstate").textContent = r && r.loads !== undefined ? `Done: ${r.loads} pages, ${r.jobs} jobs.` : "Finished: " + JSON.stringify(r || {});
  renderLog();
}

$("one").addEventListener("click", () => run(true));
$("full").addEventListener("click", () => run(false));
render(); renderLog(); setInterval(renderLog, 4000);
