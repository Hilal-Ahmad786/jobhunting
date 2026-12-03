// Reads job listings from the page the user is looking at. Runs only when the user clicks the extension button.
// Read-only: it never clicks, navigates or submits anything.
(function () {
  const MAX = 150;
  const NOISE = /^(promoted|easy apply|viewed|actively (hiring|recruiting)|new|save|saved|apply|apply now|view job|see details|reposted|with verification|hot|başvur\w*|ilan\w*)$/i;
  const GENERIC_JOB_HREF = /\/(jobs?|ilan|ilani|is-ilani|vacanc\w*|position|positions|career|careers|opening|openings|gig|freelance-jobs)[\/\-~]/i;

  // Lines that describe the posting rather than name the employer/place (Upwork tiles are full of these)
  const META = /^(posted|hourly|fixed[- ]price|est\.?|budget|entry level|intermediate|expert|proposals?|payment verified|payment unverified|\$|â‚º|tl\b|connects|duration|less than|more than|\d+\s*(hours?|minutes?|days?|weeks?|months?)\b|saat|dakika)/i;
  const clean = (t) => (t || "").replace(/\s+/g, " ").trim();

  function fromJsonLd() {
    const out = [];
    const visit = (node) => {
      if (!node || typeof node !== "object") return;
      if (Array.isArray(node)) { node.forEach(visit); return; }
      const type = [].concat(node["@type"] || []);
      if (type.includes("JobPosting")) {
        const loc = [].concat(node.jobLocation || [])[0] || {};
        const addr = loc.address || {};
        const place = [addr.addressLocality, addr.addressRegion, addr.addressCountry && (addr.addressCountry.name || addr.addressCountry)]
          .filter(Boolean).join(", ");
        const org = node.hiringOrganization || {};
        out.push({
          title: clean(node.title),
          company: clean(typeof org === "string" ? org : org.name),
          location: place,
          remote: String(node.jobLocationType || "").toUpperCase().includes("TELECOMMUTE"),
          url: node.url || location.href,
          postedDate: node.datePosted || "",
          description: clean((node.description || "").replace(/<[^>]+>/g, " ")).slice(0, 1500),
        });
      }
      Object.values(node).forEach((v) => { if (v && typeof v === "object") visit(v); });
    };
    document.querySelectorAll('script[type="application/ld+json"]').forEach((s) => {
      try { visit(JSON.parse(s.textContent)); } catch (e) { /* ignore malformed blocks */ }
    });
    return out;
  }

  function sitePattern() {
    const host = location.hostname.replace(/^www\./, "");
    const sites = window.__JH_SITES || {};
    for (const domain of Object.keys(sites)) {
      if (host === domain || host.endsWith("." + domain)) return { re: new RegExp(sites[domain].href, "i"), name: sites[domain].name };
    }
    return { re: GENERIC_JOB_HREF, name: host };
  }

  function fromLinks(pattern) {
    const out = [];
    for (const a of document.querySelectorAll("a[href]")) {
      const href = a.href;
      if (!pattern.test(href)) continue;
      const title = clean(a.getAttribute("aria-label") || a.innerText || a.textContent).split(/\n/)[0];
      if (title.length < 4 || title.length > 160) continue;
      let card = a;
      for (let i = 0; i < 7 && card.parentElement; i++) {
        card = card.parentElement;
        const txt = card.innerText || "";
        const marker = /^(LI|ARTICLE|TR)$/.test(card.tagName) ||
          /card|job|result|listing|posting|item|ilan/i.test((card.className || "") + " " + (card.getAttribute("data-test") || ""));
        if (txt.length >= 40 && marker) break;
      }
      const seen = new Set([title.toLowerCase()]);
      const lines = (card.innerText || "").split("\n").map(clean).filter((l) => l && l.length < 120 && !NOISE.test(l))
        .filter((l) => { const k = l.toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 12);
      const named = lines.filter((l) => !META.test(l));
      // Upwork clients are anonymous: the first plain line is the description, not an employer
      const company = /(^|\.)upwork\.com$/.test(location.hostname) ? "Upwork client" : (named[0] || "");
      const place = named.slice(1).find((l) => /,|remote|uzaktan|hybrid|hibrit|on-?site/i.test(l)) || "";
      out.push({ title, company, location: place, url: href, description: lines.join(" • ") });
    }
    return out;
  }

  // Upwork-style result tiles: <article data-test="JobTile"> ... <a data-test="job-tile-title-link" href="/jobs/...">
  function fromTiles() {
    const out = [];
    document.querySelectorAll('[data-test="JobTile"], [data-test="job-tile-list"] > *, article[data-ev-job-uid]').forEach((tile) => {
      const a = tile.querySelector('a[data-test*="title"], a[href*="/jobs/"], h2 a, h3 a');
      if (!a) return;
      const title = clean(a.innerText || a.textContent);
      if (title.length < 4) return;
      out.push({ title, company: /(^|\.)upwork\.com$/.test(location.hostname) ? "Upwork client" : "", location: "",
        url: a.href, description: clean(tile.innerText).slice(0, 600) });
    });
    return out;
  }

  // What the page offers, for debugging when nothing is found (no page text is included).
  window.__jhDiagnose = function () {
    const hrefs = Array.from(document.querySelectorAll("a[href]")).map((a) => a.href);
    const interesting = hrefs.filter((h) => /job|ilan|~0|%7E0|freelance|position|career/i.test(h));
    const pattern = sitePattern();
    return {
      host: location.hostname, path: location.pathname,
      anchors: hrefs.length, jsonLdBlocks: document.querySelectorAll('script[type="application/ld+json"]').length,
      siteName: pattern.name, matchSite: hrefs.filter((h) => pattern.re.test(h)).length,
      matchGeneric: hrefs.filter((h) => GENERIC_JOB_HREF.test(h)).length,
      dataTestTiles: document.querySelectorAll('[data-test="JobTile"]').length,
      sampleHrefs: interesting.slice(0, 10).map((h) => h.replace(/[?#].*$/, "").slice(0, 140)),
    };
  };

  window.__jhExtract = function () {
    const pattern = sitePattern();
    const jobs = [];
    const seen = new Set();
    const add = (j) => {
      if (!j.title || !j.url) return;
      const key = j.url.split("#")[0].split("?")[0];
      if (seen.has(key)) return;
      seen.add(key);
      jobs.push(j);
    };
    fromJsonLd().forEach(add);          // structured data first: most accurate
    fromLinks(pattern.re).forEach(add); // then job links (search result pages)
    if (!jobs.length) fromLinks(GENERIC_JOB_HREF).forEach(add);   // the site's pattern may be out of date: try general detection
    if (!jobs.length) fromTiles().forEach(add);                    // last resort: tiles marked with data-test attributes
    return { page: { url: location.href, title: document.title, site: pattern.name }, jobs: jobs.slice(0, MAX) };
  };
})();
