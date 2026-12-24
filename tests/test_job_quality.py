from core.ingest.card_parser import parse_card, repair_job
from core.utils.blocklist import Blocklist
from core.utils.dedupe import dedupe
from core.utils.inbox_store import InboxStore
from core.utils.learning import LearnedPreferences
from core.utils.links import posting_url


def J(title, company, url, source="X", city="", desc=""):
    return {"title": title, "company": {"name": company}, "url": url, "source": source,
            "location": {"city": city}, "description": desc}


def test_kariyer_card_parse():
    card = parse_card("Sponsorlu İlan • Teknik Ofis Mühendisi • DENTAŞ A.Ş. • İstanbul(Avr.) • Hibrit • "
                      "bookmark_border • more_vert • Tam zamanlı • update • 7 saat")
    assert card["title"] == "Teknik Ofis Mühendisi" and card["company"] == "DENTAŞ A.Ş."
    assert card["location_text"] == "İstanbul, Turkey" and card["mode"] == "hybrid"


def test_repair_job_only_kariyer():
    job = J("x", "Unknown", "https://www.kariyer.net/is-ilani/1",
            desc="İnşaat Mühendisi • ACME İnşaat • Ankara • İş Yerinde • Tam zamanlı")
    assert repair_job(job) and job["company"]["name"] == "ACME İnşaat" and job["location"]["city"] == "Ankara"
    other = J("x", "Unknown", "https://other.com/1", desc="A • B • Ankara")
    assert not repair_job(other)


def test_blocklist_whole_words(tmp_path):
    bl = Blocklist(tmp_path / "b.json")
    bl.add_keyword("intern")
    bl.add_company("Bad Corp")
    assert bl.is_blocked(J("Marketing Intern", "A", "u1"))
    assert not bl.is_blocked(J("Internal Tools Developer", "A", "u2"))
    assert not bl.is_blocked(J("International Sales", "A", "u3"))
    assert bl.is_blocked(J("Dev", "bad corp", "u4"))
    assert not bl.add_company("Unknown")                      # placeholders can't be blocked
    assert Blocklist(tmp_path / "b.json").companies == ["Bad Corp"]   # persisted


def test_dedupe_merges_and_keeps_links():
    jobs = [J("Civil Engineer", "Acme", "https://jooble.org/jdp/1", "Jooble", "Ankara", "x"),
            J("Civil Engineer", "ACME", "https://kariyer.net/is-ilani/1", "Kariyer.net", "Ankara", "long text here"),
            J("Civil Engineer", "Unknown", "https://a/1"), J("Civil Engineer", "Unknown", "https://a/2")]
    out = dedupe(jobs)
    assert len(out) == 3                                   # unknown employers are never merged
    merged = out[0]
    assert merged["source"] == "Kariyer.net" and len(merged["extra_data"]["all_urls"]) == 2
    assert "extra_data" not in jobs[1] or not jobs[1].get("extra_data")   # originals untouched


def test_jooble_prefers_duplicate_link():
    job = J("A", "B", "https://jooble.org/jdp/1")
    job["extra_data"] = {"all_urls": ["https://jooble.org/jdp/1", "https://kariyer.net/x"]}
    assert posting_url(job) == "https://kariyer.net/x"


def test_decision_covers_duplicates_and_undo(tmp_path):
    store = InboxStore(tmp_path / "d.json")
    merged = J("A", "B", "https://one")
    merged["extra_data"] = {"all_urls": ["https://one", "https://two"]}
    store.decide(merged, "skipped", "other")
    assert store.status(J("A", "B", "https://two")) == "skipped"
    assert store.counts()["skipped"] == 1
    store.undo()
    assert store.status(J("A", "B", "https://two")) is None


def test_learning_needs_samples_and_ignores_location_skips():
    data = {f"k{i}": {"status": "approved", "title": "React Developer"} for i in range(4)}
    prefs = LearnedPreferences(data)
    assert prefs.adjust({"title": "React Native Developer"})[0] > 0
    assert prefs.adjust({"title": "Accountant"}) == (0, "")
    few = LearnedPreferences({"a": {"status": "approved", "title": "React Developer"}})
    assert few.adjust({"title": "React Developer"}) == (0, "")
    neg = LearnedPreferences({f"k{i}": {"status": "skipped", "reason": "wrong_location", "title": "Sales Manager"}
                              for i in range(5)})
    assert neg.adjust({"title": "Sales Manager"}) == (0, "")
    bad = LearnedPreferences({f"k{i}": {"status": "skipped", "reason": "not_my_field", "title": "Sales Manager"}
                              for i in range(5)})
    d = bad.adjust({"title": "Sales Manager"})[0]
    assert -10 <= d < 0
