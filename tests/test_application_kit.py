from datetime import date

from core.utils.application_kit import (AnswerTemplates, cover_letter, cv_tips, detect_language, followup_email)

JOB = {"title": "Frontend Developer", "company": {"name": "Acme"}, "url": "https://x.com/1",
       "description": "We use React and TypeScript with Docker."}
PROFILE = {"name": "Ada", "email": "ada@x.com", "skills": ["React"], "current_title": "Web developer",
           "experience_years": 4}


def test_cover_letter_uses_only_profile_facts_and_marks_gaps():
    text = cover_letter(JOB, PROFILE, "en")
    assert "Acme" in text and "react" in text.lower() and "4 years" in text
    assert "typescript" not in text.lower()           # not claimed: not in the profile
    assert "[ADD 1-2 CONCRETE" in text
    empty = cover_letter(JOB, {}, "en")
    assert "[YOUR NAME]" in empty and "[YOUR PROFESSION" in empty


def test_turkish_detection_and_letter():
    job = {"title": "İnşaat Mühendisi", "company": {"name": "Yapı A.Ş."}, "url": "https://www.kariyer.net/is-ilani/1"}
    assert detect_language(job) == "tr" and detect_language(JOB) == "en"
    assert "Sayın Yapı A.Ş." in cover_letter(job, PROFILE)


def test_cv_tips_split_strengths_and_gaps():
    tips = cv_tips(JOB, PROFILE, "I know docker well")
    assert "react" in tips["strengths"] and "docker" in tips["strengths"]
    assert "typescript" in tips["add_if_true"]


def test_answers_persist_and_default_blank(tmp_path):
    store = AnswerTemplates(tmp_path / "a.json")
    assert store.get("salary") == ""                # never invented
    store.set("salary", "50k")
    assert AnswerTemplates(tmp_path / "a.json").get("salary") == "50k"


def test_followup_email():
    mail = followup_email({"job_title": "Dev", "company": "Acme", "applied_date": "2026-12-01"}, PROFILE, "en",
                          today=date(2026, 12, 11))
    assert mail["days_since_applied"] == 10 and "Dev" in mail["subject"] and "Acme" in mail["body"]
    assert "Merhaba" in followup_email({"job_title": "Dev"}, {}, "tr")["body"]


# ---- weekly report + market
from datetime import datetime

from core.utils import market, weekly_report


def test_weekly_report_stats_and_text():
    apps = [{"status": "applied", "applied_date": "2026-12-24", "source": "Kariyer.net"},
            {"status": "interview", "applied_date": "2026-11-01", "source": "LinkedIn"},
            {"status": "draft"}]
    stats = weekly_report.build_stats(apps, {}, today=date(2026, 12, 26))
    assert stats["applied_week"] == 1 and stats["applied_total"] == 2 and stats["response_rate"] == 50
    text = weekly_report.format_report(stats)
    assert "50%" in text and "Kariyer.net" in text and "Drafts still to apply to: <b>1</b>" in text
    empty = weekly_report.format_report(weekly_report.build_stats([], {}))
    assert "not enough data" in empty


def test_weekly_due_once_on_monday(tmp_path):
    monday = datetime(2026, 12, 21, 10, 0)
    assert weekly_report.is_due(monday, "")
    assert not weekly_report.is_due(monday, "2026-12-21")
    assert not weekly_report.is_due(datetime(2026, 12, 22, 10, 0), "")
    assert not weekly_report.is_due(datetime(2026, 12, 21, 8, 0), "")


def test_market_never_mixes_currencies():
    jobs = [{"title": "Civil Engineer", "salary": {"min_amount": 1000, "max_amount": 2000, "currency": "USD", "period": "month"}},
            {"title": "Civil Engineer", "salary": {"min_amount": 50000, "currency": "TRY", "period": "month"}},
            {"title": "Civil Engineer", "salary": {"min_amount": 3000, "currency": "USD", "period": "month"}},
            {"title": "Civil Engineer"}]
    groups = market.salary_groups(jobs)
    assert {(g["currency"], g["n"]) for g in groups} == {("USD", 2), ("TRY", 1)}
    snap = market.snapshot(jobs)
    assert snap["total"] == 4 and snap["with_salary"] == 3 and snap["roles"][0][0] == "Civil Engineer"


from core.utils.source_status import classify, short_status, summarize


def test_source_errors_are_classified():
    errors = ["Jooble: JOOBLE_API_KEY not set (free at jooble.org/api/about)",
              "Indeed: Request error: 403 Client Error: Forbidden",
              "Indeed: Request error: 403 Client Error: Forbidden",
              "Adzuna: Adzuna has no index for 'Turkey'"]
    rows = summarize(errors)
    assert [(r["source"], r["kind"]) for r in rows] == [("Jooble", "no_key"), ("Indeed", "blocked"), ("Adzuna", "no_results")]
    assert "3 sources" in short_status(errors) and short_status([]) == ""
    assert classify("weird")["kind"] == "other"
