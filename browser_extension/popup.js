const $ = (id) => document.getElementById(id);
let found = [];
let page = {};

async function settings() {
  const s = await chrome.storage.local.get({ token: "", port: 8765 });
  return { token: s.token, port: s.port || 8765 };
}

function setStatus(text, cls) {
  const el = $("status");
  el.textContent = text;
  el.className = "status " + (cls || "");
}

async function api(path, options = {}) {
  const { token, port } = await settings();
  if (!token) throw new Error("no-token");
  const res = await fetch(`http://127.0.0.1:${port}${path}`, {
    ...options,
    headers: { "X-JH-Token": token, "Content-Type": "application/json" },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || String(res.status));
  return body;
}

async function checkConnection() {
  try {
    await api("/api/ping");
    setStatus("Connected to Job Hunter", "ok");
    return true;
  } catch (e) {
    if (e.message === "no-token") setStatus("Paste your token in Connection settings below.", "warn");
    else if (e.message === "wrong token") setStatus("Wrong token. Copy it again from the app.", "bad");
    else setStatus("Can't reach the app. Is Job Hunter running?", "bad");
    return false;
  }
}

async function readPage() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || !/^https?:/.test(tab.url || "")) {
    $("site").textContent = "Open a job search or job page first.";
    return;
  }
  try {
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["sites.js", "extract.js"] });
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => window.__jhExtract() });
    found = result.jobs;
    page = result.page;
    $("site").textContent = `${page.site || new URL(tab.url).hostname}: found ${found.length} job${found.length === 1 ? "" : "s"} on this page`;
    $("jobs").replaceChildren(...found.slice(0, 8).map((j) => {
      const row = document.createElement("div");
      row.className = "job";
      const b = document.createElement("b");
      b.textContent = j.title;
      const s = document.createElement("span");
      s.textContent = [j.company, j.location].filter(Boolean).join(" · ");
      row.append(b, s);
      return row;
    }));
  } catch (e) {
    $("site").textContent = "Can't read this page (Chrome blocks some pages).";
  }
}

async function refresh() {
  await readPage();
  const connected = await checkConnection();
  $("send").disabled = !(connected && found.length);
  $("report").classList.toggle("hidden", found.length > 0);
  $("send").textContent = found.length ? `Send ${found.length} job${found.length === 1 ? "" : "s"}` : "No jobs found on this page";
}

$("send").addEventListener("click", async () => {
  $("send").disabled = true;
  try {
    const r = await api("/api/jobs", { method: "POST", body: JSON.stringify({ jobs: found, pageUrl: page.url, pageTitle: page.title }) });
    setStatus(`Sent. ${r.new} new, ${r.received - r.new} already known.`, "ok");
  } catch (e) {
    setStatus("Couldn't send: " + e.message, "bad");
    $("send").disabled = false;
  }
});

$("report").addEventListener("click", async () => {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["sites.js", "extract.js"] });
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: () => window.__jhDiagnose() });
    await navigator.clipboard.writeText(JSON.stringify(result, null, 1));
    setStatus("Report copied. Paste it to whoever is helping you (it has no page text).", "ok");
  } catch (e) {
    setStatus("Couldn't build a report: " + e.message, "bad");
  }
});

$("options").addEventListener("click", () => chrome.runtime.openOptionsPage());
$("toggle").addEventListener("click", () => $("settings").classList.toggle("hidden"));
$("save").addEventListener("click", async () => {
  await chrome.storage.local.set({ token: $("token").value.trim(), port: Number($("port").value) || 8765 });
  refresh();
});

(async () => {
  const s = await settings();
  $("token").value = s.token;
  $("port").value = s.port;
  refresh();
})();
