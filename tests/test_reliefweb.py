from core.scrapers.scraper_manager import ScraperManager

FAKE = {"data": [{"fields": {
    "title": "Shelter Programme Assistant", "url": "https://reliefweb.int/job/1/shelter-assistant",
    "source": [{"name": "Acme Relief"}], "country": [{"name": "Türkiye"}], "city": [{"name": "Gaziantep"}],
    "date": {"created": "2026-12-20T10:00:00+00:00"}, "body": "<p>Support shelter work.</p>",
    "type": [{"name": "Job"}], "career_categories": [{"name": "Program/Project Management"}],
    "experience": [{"name": "0-2 years"}]}}]}


class FakeResponse:
    def json(self):
        return FAKE


def make(monkeypatch, env=True):
    if env:
        monkeypatch.setenv("RELIEFWEB_APPNAME", "approved-name")
    else:
        monkeypatch.delenv("RELIEFWEB_APPNAME", raising=False)
    manager = ScraperManager(None)
    scraper = manager._create_scraper_instance("ReliefWeb", manager.scraper_configs["ReliefWeb"])
    assert scraper is not None
    return scraper


def test_reliefweb_parses_and_sends_country_filter(monkeypatch):
    scraper = make(monkeypatch)
    sent = {}

    def fake_request(url, method="GET", **kw):
        sent.update(url=url, **kw)
        return FakeResponse()
    monkeypatch.setattr(scraper, "safe_request", fake_request)
    jobs = scraper.scrape_jobs("shelter", "Gaziantep, Turkey")
    assert "appname=approved-name" in sent["url"] and sent["json"]["filter"]["value"] == "Turkey"
    job = jobs[0]
    assert job.title == "Shelter Programme Assistant" and job.company.name == "Acme Relief"
    assert job.location.city == "Gaziantep, Türkiye" and job.source == "ReliefWeb"


def test_reliefweb_without_appname_explains(monkeypatch):
    scraper = make(monkeypatch, env=False)
    assert scraper.scrape_jobs("x", "") == []
    assert "RELIEFWEB_APPNAME" in scraper.stats["errors"][0]
