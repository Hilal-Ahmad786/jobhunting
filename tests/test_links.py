from core.utils.links import posting_url


def test_jooble_becomes_search():
    u = posting_url({"url": "https://jooble.org/jdp/123", "title": "Civil Engineer", "company": {"name": "Acme"}})
    assert u.startswith("https://www.google.com/search?q=Civil+Engineer+Acme")


def test_other_links_unchanged():
    assert posting_url({"url": "https://kariyer.net/x"}) == "https://kariyer.net/x"
