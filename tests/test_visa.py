from core.utils import visa


def test_visa_signals():
    assert visa.signal("We offer visa sponsorship and a relocation package") == "sponsors"
    assert visa.signal("Fully remote, work from anywhere") == "sponsors"
    assert visa.signal("Candidates must be authorized to work in the US. No visa sponsorship.") == "restricted"
    assert visa.signal("Must reside in the United States") == "restricted"
    assert visa.signal("We do not offer sponsorship; relocation assistance is not available") == "restricted"
    assert visa.signal("Build React apps with a friendly team") == "unknown"


def test_score_adjust_is_milder_for_remote():
    assert visa.score_adjust("sponsors", False) > 0
    assert visa.score_adjust("restricted", True) > visa.score_adjust("restricted", False)
    assert visa.score_adjust("unknown", True) == 0


def test_careers_scraper_filters_titles_and_links_to_employer(monkeypatch):
    from core.scrapers.api_sources import CompanyCareersScraper
    s = CompanyCareersScraper()
    monkeypatch.setattr(s, "_get_json", lambda url, **kw: {"jobs": [
        {"title": "Senior Full Stack Engineer", "absolute_url": "https://boards.greenhouse.io/x/jobs/1", "location": {"name": "Remote"}, "content": "d"},
        {"title": "Staff Engineer", "absolute_url": "https://boards.greenhouse.io/x/jobs/2", "location": {"name": "NY"}, "content": "d"},
        {"title": "Account Executive", "absolute_url": "https://boards.greenhouse.io/x/jobs/3", "location": {"name": "NY"}, "content": "d"}]})
    jobs = s.scrape_jobs("greenhouse:x")
    assert [j.title for j in jobs] == ["Senior Full Stack Engineer"] and jobs[0].location.is_remote
    assert jobs[0].url.startswith("https://boards.greenhouse.io") and jobs[0].source == "Careers: x"
