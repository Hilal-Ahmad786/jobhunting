from pathlib import Path

import pytest

from core.utils.application_kit import cover_letter, cv_facts
from core.utils.cv_library import CVLibrary, save_library_dir


def _make(tmp_path: Path):
    """A tiny library with the same layout as the real one (empty PDFs are fine: text just comes back empty)."""
    for kind, ext in (("PDF", ".pdf"), ("Word", ".docx")):
        for lang, names in {"English": ["01_Hilal_Ahmad_CV_Civil_Engineer", "08_Hilal_Ahmad_CV_Full_Stack_Developer",
                                         "12_Hilal_Ahmad_CV_SEO_Specialist"],
                            "Turkish": ["17_Hilal_Ahmad_CV_Insaat_Muhendisi"],
                            "German": ["25_Hilal_Ahmad_CV_Webentwickler"]}.items():
            d = tmp_path / kind / lang
            d.mkdir(parents=True, exist_ok=True)
            for n in names:
                (d / f"{n}{ext}").write_bytes(b"")
    return CVLibrary(tmp_path)


def test_scan_groups_pdf_and_word_per_cv(tmp_path):
    lib = _make(tmp_path)
    assert len(lib) == 5
    cv = next(c for c in lib.cvs if c.number == 8)
    assert cv.pdf and cv.docx and cv.role == "Full Stack Developer" and cv.language == "en"


@pytest.mark.parametrize("title,desc,expect", [
    ("İnşaat Mühendisi", "Şantiye kariyer.net", 17),
    ("Civil Engineer", "site works", 1),
    ("React Developer", "Next.js", 8),
    ("SEO Specialist", "organic", 12),
    ("Webentwickler (m/w/d)", "Wir suchen", 25),
])
def test_best_cv_for_job(tmp_path, title, desc, expect):
    lib = _make(tmp_path)
    best = lib.best_for({"title": title, "description": desc})[0]
    assert best.cv.number == expect and best.why


def test_missing_folder_is_empty_not_an_error(tmp_path):
    lib = CVLibrary(tmp_path / "nope")
    assert len(lib) == 0 and lib.best_for({"title": "x"}) == []


def test_save_library_dir_roundtrip(tmp_path):
    prefs = tmp_path / "prefs.json"
    prefs.write_text('{"keep": 1}')
    save_library_dir("/some/where", prefs)
    import json
    assert json.loads(prefs.read_text()) == {"keep": 1, "cv_library_dir": "/some/where"}


CV_TEXT = """Hilal Ahmad
Full-Stack Developer | React, Next.js, Node.js

Phone number: (+90) 552 567 71 64 | Email address: info@paksofts.com
Skills: React, Next.js, Node.js, PostgreSQL"""


def test_cv_facts_and_letter_use_the_chosen_cv():
    facts = cv_facts(CV_TEXT)
    assert facts == {"title": "Full-Stack Developer", "email": "info@paksofts.com", "phone": "(+90) 552 567 71 64"}
    job = {"title": "React Developer", "company": "Acme", "description": "React and Next.js"}
    letter = cover_letter(job, {"name": "Hilal", "email": "other@gmail.com", "skills": []}, "en", CV_TEXT)
    assert "info@paksofts.com" in letter and "other@gmail.com" not in letter
    assert "Full-Stack Developer" in letter and "react" in letter and "[2-3 SKILLS" not in letter


def test_letter_without_cv_is_unchanged():
    letter = cover_letter({"title": "T", "company": "Acme", "description": ""}, {"name": "A", "email": "a@b.co"}, "en")
    assert "[YOUR PROFESSION" in letter and "a@b.co" in letter
