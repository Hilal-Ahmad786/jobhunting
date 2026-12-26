"""Daily job intake from the free API sources (Adzuna, Remotive, Jobicy, Himalayas, Arbeitnow, Working Nomads).

Read-only: it only fetches public listings, keeps those the matcher scores well, and stores NEW ones (by URL) in the
jobs database, where the Review Inbox picks them up. It never applies and never touches existing rows.
Settings live in data/job_feeds.json (created with defaults on first run) and can be edited by hand.
"""
import json
from pathlib import Path
from typing import Callable, Dict, List, Optional

CONFIG_FILE = Path("data/job_feeds.json")
DEFAULTS: Dict = {
    "min_score": 45,
    "per_query": 25,
    "adzuna_keywords": ["civil engineer", "site engineer", "full stack developer", "seo specialist", "e-commerce specialist"],
    "adzuna_countries": ["Germany", "Netherlands", "United Kingdom"],
    "remote_keywords": ["full stack developer", "web developer", "civil engineer", "seo", "python automation"],
    "remote_sources": ["RemotiveScraper", "JobicyScraper", "HimalayasScraper", "WorkingNomadsScraper"],
    "arbeitnow_keywords": ["full stack developer", "web developer", "civil engineer"],
    # Jooble's free key allows 100 requests/day and each call may use 2, so keep this list short (<= ~15 calls)
    "jooble_keywords": ["full stack developer", "civil engineer", "seo specialist", "web developer", "python automation"],
    "reed_keywords": ["civil engineer", "site engineer", "full stack developer", "seo specialist", "e-commerce manager"],
    "careerjet_keywords": ["civil engineer", "site engineer", "full stack developer", "seo specialist"],
    "careerjet_locales": ["en_GB", "de_DE", "nl_NL", "fr_FR"],
    "bundesagentur_keywords": ["Bauingenieur", "Fullstack Entwickler", "Webentwickler", "SEO", "Python Entwickler"],
    # Company career pages (public ATS APIs). Format 'ats:token'. Add your own: greenhouse / lever / ashby / workable.
    "watchlist": ["greenhouse:gitlab", "greenhouse:cloudflare", "greenhouse:figma", "greenhouse:datadog", "greenhouse:mongodb",
                  "greenhouse:elastic", "greenhouse:vercel", "greenhouse:stripe", "greenhouse:asana", "greenhouse:pagerduty",
                  "greenhouse:fastly", "greenhouse:dropbox", "greenhouse:twilio", "greenhouse:coinbase",
                  "greenhouse:hubspotjobs", "greenhouse:canonical", "lever:palantir", "ashby:supabase", "ashby:posthog",
                  "ashby:linear", "ashby:notion", "ashby:ramp", "ashby:openai", "ashby:zapier", "ashby:sanity"],
    "jooble_locations": ["remote", "Germany", "Netherlands"],
}


def load_config(path: Path = CONFIG_FILE) -> Dict:
    try:
        cfg = {**DEFAULTS, **json.loads(path.read_text())}
    except (OSError, ValueError):
        cfg = dict(DEFAULTS)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(DEFAULTS, indent=2))
        except OSError:
            pass
    return cfg


def plan(cfg: Dict) -> List[tuple]:
    """(scraper class name, keywords, location) for every call of one daily run."""
    calls = []
    for kw in cfg["adzuna_keywords"]:
        for country in cfg["adzuna_countries"]:
            calls.append(("AdzunaAPIScraper", kw, country))
    for cls in cfg["remote_sources"]:
        for kw in cfg["remote_keywords"]:
            calls.append((cls, kw, ""))
    for kw in cfg["arbeitnow_keywords"]:
        calls.append(("ArbeitnowScraper", kw, "Germany"))
    for kw in cfg["reed_keywords"]:
        calls.append(("ReedAPIScraper", kw, ""))
    for kw in cfg["careerjet_keywords"]:
        for loc in cfg["careerjet_locales"]:
            calls.append(("CareerjetAPIScraper", kw, loc))
    for kw in cfg["bundesagentur_keywords"]:
        calls.append(("BundesagenturScraper", kw, "Germany"))
    for entry in cfg["watchlist"]:
        calls.append(("CompanyCareersScraper", entry, ""))
    for kw in cfg["jooble_keywords"]:
        for loc in cfg["jooble_locations"]:
            calls.append(("JoobleAPIScraper", kw, loc))
    return calls


def run(db_path: str = "data/job_hunter.db", cfg: Optional[Dict] = None, make_scraper: Optional[Callable] = None,
        matcher=None, log: Callable[[str], None] = print) -> Dict:
    from core.database.database_manager import DatabaseManager
    from core.scrapers import api_sources
    from core.utils import visa
    from core.utils.job_matcher import Matcher, MatchProfile
    cfg = cfg or load_config()
    make_scraper = make_scraper or (lambda name: getattr(api_sources, name)())
    matcher = matcher or Matcher(MatchProfile.load())
    manager = DatabaseManager(db_path)
    with manager.get_connection() as conn:
        known = {r[0] for r in conn.execute("SELECT url FROM jobs")}
    fetched = low = saved = errors = 0
    per_source: Dict[str, int] = {}
    for name, kw, loc in plan(cfg):
        try:
            jobs = make_scraper(name).scrape_jobs(kw, loc, limit=cfg["per_query"])
        except Exception as exc:       # noqa: BLE001 - one dead source must not stop the rest
            errors += 1
            log(f"{name} '{kw}' {loc}: {type(exc).__name__}")
            continue
        for job in jobs:
            fetched += 1
            if not job.url or job.url in known:
                continue
            known.add(job.url)
            try:
                score = float(matcher.score(job.to_dict()).score)
            except Exception:           # noqa: BLE001
                continue
            if score < cfg["min_score"]:
                low += 1
                continue
            flag = visa.signal(f"{job.title} {job.description}")
            score += visa.score_adjust(flag, bool(job.location.is_remote))
            if score < cfg["min_score"]:
                low += 1
                continue
            job.extra_data["visa"] = flag
            job.match_score = score
            manager.save_job(job)
            saved += 1
            per_source[job.source] = per_source.get(job.source, 0) + 1
    return {"fetched": fetched, "saved": saved, "below_score": low, "errors": errors, "by_source": per_source}
