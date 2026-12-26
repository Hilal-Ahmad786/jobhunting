import json
import sqlite3
from core.utils import maintenance as m
from core.utils.inbox_store import InboxStore


def _db(tmp_path):
    path = tmp_path / "j.db"
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE jobs (id INTEGER PRIMARY KEY, title TEXT, company_name TEXT, source TEXT, scraped_date TEXT, url TEXT)")
    c.executemany("INSERT INTO jobs VALUES (?,?,?,?,?,?)", [
        (1, "Teknik Ofis Mühendisi", "DENTAŞ", "Kariyer.net", "2026-12-03", "https://k/1"),
        (2, "Civil Engineering Analyst", "Meta", "Indeed", "2025-08-31", "https://indeed.com/viewjob?jk=sample-indeed-1"),
        (3, "Demo", "Acme", "Sample Data", "2025-08-29", "https://x/3"),
        (4, "Dev", "Real", "Indeed", "2026-12-01", "https://indeed.com/viewjob?jk=abc")])
    c.commit(); c.close()
    return str(path)


def test_repair_tracker_uses_clean_db_values(tmp_path):
    db = _db(tmp_path)
    apps = [{"id": 1, "job_id": 1, "job_title": "Sponsorlu İlan Teknik Ofis Mühendisi DENTAŞ bookmark_border",
             "company": "Sponsorlu İlan"}, {"id": 2, "job_id": None, "job_title": "Clean", "company": "X"}]
    assert m.repair_tracker(apps, db) == 1
    assert apps[0]["job_title"] == "Teknik Ofis Mühendisi" and apps[0]["company"] == "DENTAŞ"
    assert apps[1]["job_title"] == "Clean"


def test_fake_rows_listed_and_purge_backs_up(tmp_path):
    db = _db(tmp_path)
    assert {r[0] for r in m.find_fake_rows(db)} == {2, 3}
    assert m.purge_rows([3], db) == 1
    assert list(tmp_path.glob("j.db.bak-*"))
    assert {r[0] for r in m.find_fake_rows(db)} == {2}


def test_external_merge_dedupes_and_hides_from_inbox(tmp_path):
    ext, store = tmp_path / "e.jsonl", InboxStore(tmp_path / "d.json")
    m.log_external_application("Dijital Pazarlama Uzmanı", "Daikin", "https://kariyer.net/is-ilani/x-1", "Kariyer.net", True, path=ext)
    m.log_external_application("Dijital Pazarlama Uzmanı", "Daikin", "https://kariyer.net/is-ilani/x-1", path=ext)
    apps = [{"id": 1, "job_title": "Other", "company": "Y", "status": "draft"}]
    assert m.merge_external(apps, store, ext) == 1
    assert m.merge_external(apps, store, ext) == 0          # idempotent
    assert apps[-1]["status"] == "applied" and apps[-1]["id"] == 2
    assert store.status({"url": "https://kariyer.net/is-ilani/x-1"}) == "approved"
