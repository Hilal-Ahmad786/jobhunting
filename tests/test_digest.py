from datetime import date, datetime

from core.utils.digest import apply_by_date, apply_reminders, format_digest, is_due, load_last_sent, save_last_sent

TODAY = date(2026, 12, 4)


def test_apply_by_is_two_days_out():
    assert apply_by_date(TODAY) == "2026-12-06"


def test_apply_reminders_only_overdue_drafts():
    apps = [
        {"status": "draft", "apply_by": "2026-12-03", "job_title": "A", "company": "X"},
        {"status": "draft", "apply_by": "2026-12-04", "job_title": "B", "company": "Y"},
        {"status": "draft", "apply_by": "2026-12-09", "job_title": "C", "company": "Z"},
        {"status": "applied", "apply_by": "2026-12-01", "job_title": "D", "company": "W"},
        {"status": "draft", "job_title": "E", "company": "V"},
        {"status": "draft", "apply_by": "garbage", "job_title": "F", "company": "U"},
    ]
    out = apply_reminders(apps, TODAY)
    assert [r["title"] for r in out] == ["A", "B"] and out[0]["days_late"] == 1


def test_is_due_once_per_day_after_time():
    assert not is_due(datetime(2026, 12, 4, 8, 59), "09:00", None)
    assert is_due(datetime(2026, 12, 4, 9, 0), "09:00", "2026-12-03")
    assert not is_due(datetime(2026, 12, 4, 15, 0), "09:00", "2026-12-04")
    assert is_due(datetime(2026, 12, 4, 15, 0), "bad", None)      # bad value falls back to 09:00


def test_format_digest_sections_and_escaping():
    job = {"title": "Civil <Engineer>", "company": {"name": "Acme & Co"}, "url": "https://x.test/1", "source": "Kariyer"}
    text = format_digest([(job, 82)], 12, [{"title": "T", "company": "C", "url": "", "days_late": 2}],
                         [("Foo", "Dev")], TODAY)
    assert "Apply today (1)" in text and "2d overdue" in text and "Follow up (1)" in text
    assert "82%" in text and "12 waiting" in text
    assert "&lt;Engineer&gt;" in text and "Acme &amp; Co" in text and "<Engineer>" not in text


def test_format_digest_empty_is_blank():
    assert format_digest([], 0, [], [], TODAY) == ""


def test_state_roundtrip(tmp_path):
    path = tmp_path / "s.json"
    assert load_last_sent(path) is None
    save_last_sent("2026-12-04", path)
    assert load_last_sent(path) == "2026-12-04"


def test_clean_title_strips_card_junk():
    from core.ingest.external_jobs import clean_title
    assert clean_title("C Grafik Tasarımcı Kocaeli İş Yerinde bookmark_border more_vert Tam zamanlı 2 gün") == "C Grafik Tasarımcı Kocaeli İş Yerinde"
    assert clean_title("Teknik Ofis Mühendisi bookmark_border more_vert Tam zamanlı update 7 saat") == "Teknik Ofis Mühendisi"
    assert clean_title("Civil Engineer - Remote") == "Civil Engineer - Remote"
