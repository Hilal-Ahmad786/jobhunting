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
