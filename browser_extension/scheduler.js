// Pure scheduling/safety logic for auto-search (no chrome.* calls, so it can be unit-tested in Node).
(function (root) {
  const HOUR = 3600 * 1000;
  const BLOCK_MARKERS = ["captcha", "are you a robot", "unusual activity", "unusual traffic", "verify you are human",
    "security check", "access denied", "robot olmadığınızı", "güvenlik doğrulaması", "insan olduğunuzu"];
  const LOGIN_PATH = /\/(login|signin|authwall|uyegirisi|giris|checkpoint)(\/|$|\?)/i;

  function parseTime(s) {
    const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || "").trim());
    if (!m) return null;
    const h = Number(m[1]), min = Number(m[2]);
    return h < 24 && min < 60 ? { h, m: min } : null;
  }

  // Next local-time occurrence (ms since epoch) of "HH:MM" strictly after `now`.
  function nextRun(time, now) {
    const t = parseTime(time);
    if (!t) return null;
    const d = new Date(now);
    d.setHours(t.h, t.m, 0, 0);
    if (d.getTime() <= now) d.setDate(d.getDate() + 1);
    return d.getTime();
  }

  function dayKey(now) {
    const d = new Date(now);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  // counts = { site: { day: "YYYY-MM-DD", loads: n } }  (resets itself each local day)
  function used(counts, site, now) {
    const c = counts[site];
    return c && c.day === dayKey(now) ? c.loads : 0;
  }
  function canLoad(counts, site, cap, now) {
    const u = used(counts, site, now);
    return { ok: u < cap, used: u };
  }
  function bumpCount(counts, site, now) {
    counts[site] = { day: dayKey(now), loads: used(counts, site, now) + 1 };
    return counts;
  }

  function isBlocked(blocked, site, now) {
    return (blocked[site] || 0) > now;
  }
  function blockUntil(now, hours) {
    return now + (hours || 24) * HOUR;
  }

  // Polite spacing between page loads
  function pickGap(range, rnd) {
    const [lo, hi] = range && range.length === 2 ? range : [45, 120];
    return Math.round((lo + (hi - lo) * (rnd === undefined ? Math.random() : rnd)) * 1000);
  }

  function groupBySite(visits) {
    const out = {};
    for (const v of visits || []) (out[v.site] = out[v.site] || []).push(v);
    return out;
  }

  // info = { url, title, text }. Returns a reason string when the page is a login wall / CAPTCHA, else null.
  function detectBlock(info) {
    let path = "";
    try { path = new URL(info.url).pathname; } catch (e) { path = ""; }
    if (LOGIN_PATH.test(path)) return "login required";
    const hay = ((info.title || "") + " " + (info.text || "")).toLowerCase();
    const hit = BLOCK_MARKERS.find((m) => hay.includes(m));
    return hit ? "verification requested (" + hit + ")" : null;
  }

  const api = { parseTime, nextRun, dayKey, canLoad, bumpCount, used, isBlocked, blockUntil, pickGap, groupBySite, detectBlock, HOUR };
  root.JHSched = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof self !== "undefined" ? self : globalThis);
