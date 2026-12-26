from datetime import datetime
from core.utils import daily_automation as d


def test_due_logic():
    assert not d.hunt_due(datetime(2026, 12, 27, 8, 0), {})
    assert d.hunt_due(datetime(2026, 12, 27, 8, 45), {})
    assert not d.hunt_due(datetime(2026, 12, 27, 9, 0), {"hunt_day": "2026-12-27"})
    assert d.replies_due(10_000, {"replies_ts": 0}) and not d.replies_due(10_000, {"replies_ts": 9_000})


def test_run_due_without_mailbox_is_safe(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("EMAIL_USERNAME", "EMAIL_USERNAME_2", "EMAIL_USERNAME_3"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("core.projects.feeds.FEEDS", {})
    monkeypatch.setattr("core.utils.job_feeds.run", lambda **kw: {"fetched": 0, "saved": 0, "below_score": 0, "errors": 0, "by_source": {}})
    rep = d.run_due([], datetime(2026, 12, 27, 9, 0), send=lambda t: (True, ""), log=lambda m: None)
    assert rep["hunt"] == {"new": 0, "alerted": 0} and "not configured" in rep["replies"]["error"]
    assert d._state()["hunt_day"] == "2026-12-27"


def test_job_feeds_saves_only_new_well_scored(tmp_path):
    from types import SimpleNamespace
    from core.database.database_manager import DatabaseManager
    from core.database.models import Company, Job, JobType, Location
    from core.utils import job_feeds
    db = str(tmp_path / "j.db")
    DatabaseManager(db)

    def mk(url, title):
        return Job(title=title, company=Company(name="Acme"), location=Location(city="", country="Germany"),
                   description="d", url=url, source="Adzuna", job_type=JobType.OTHER)

    class Fake:
        def scrape_jobs(self, kw, loc, limit=25):
            return [mk("https://x/1", "Good"), mk("https://x/2", "Bad"), mk("https://x/1", "Good")]

    class M:
        def score(self, d):
            return SimpleNamespace(score=80 if d["title"] == "Good" else 10)

    cfg = {**job_feeds.DEFAULTS, "adzuna_keywords": ["a"], "adzuna_countries": ["Germany"], "remote_sources": [],
           "arbeitnow_keywords": [], "jooble_keywords": [], "reed_keywords": [], "careerjet_keywords": [], "bundesagentur_keywords": [], "watchlist": []}
    res = job_feeds.run(db, cfg, lambda n: Fake(), M(), log=lambda *_: None)
    assert res["saved"] == 1 and res["below_score"] == 1
    res = job_feeds.run(db, cfg, lambda n: Fake(), M(), log=lambda *_: None)
    assert res["saved"] == 0
