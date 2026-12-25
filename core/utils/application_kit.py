"""Offline application helpers: cover letter, CV keyword tips, saved answers, follow-up emails.

No AI and no network. Everything is written only from facts in the profile; whatever is missing is left as a
visible [PLACEHOLDER] for the user to fill in. Nothing is ever sent - the user copies or exports the text.
"""
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional

from core.utils.blocklist import company_name
from core.utils.job_matcher import SKILLS
from core.utils.location_data import normalize

ANSWERS_FILE = Path("data/answer_templates.json")
_TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
_TR_WORDS = re.compile(r"\b(mühendis|uzman|müdür|yönetici|geliştirici|sorumlu|asistan|şef|teknisyen|stajyer)\w*", re.I)


def detect_language(job: Dict) -> str:
    text = f"{job.get('title', '')} {str(job.get('description', ''))[:400]}"
    if "kariyer.net" in (job.get("url") or "") or _TR_WORDS.search(text) or len(_TR_CHARS.findall(text)) >= 3:
        return "tr"
    return "en"


def _first_name(profile: Dict) -> str:
    return (profile.get("name") or "").strip()


def _ph(value, label: str) -> str:
    value = (str(value).strip() if value not in (None, 0) else "")
    return value or f"[{label}]"


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"\(?\+\d[\d\s()-]{8,}\d")


def cv_facts(cv_text: str) -> Dict[str, str]:
    """Headline (role line under the name), email and phone as printed on a CV, so a letter matches the CV attached."""
    lines = [ln.strip() for ln in (cv_text or "").splitlines() if ln.strip()]
    head = lines[1].split("|")[0].strip() if len(lines) > 1 else ""
    top = "\n".join(lines[:8])
    email, phone = _EMAIL.search(top), _PHONE.search(top)
    return {"title": head, "email": email.group(0) if email else "", "phone": phone.group(0).strip() if phone else ""}


def job_skills(job: Dict, profile: Dict, cv_text: str = "") -> Dict[str, List[str]]:
    """Skills the job text mentions, split into ones the profile / chosen CV lists and ones it doesn't."""
    text = " " + normalize(f"{job.get('title', '')} {str(job.get('description', ''))[:3000]}") + " "
    wanted = [s for s in dict.fromkeys(normalize(s) for s in SKILLS)
              if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9])", text)]
    mine = {normalize(s) for s in profile.get("skills", [])}
    if cv_text:
        cv_norm = " " + normalize(cv_text) + " "
        mine |= {s for s in wanted if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9])", cv_norm)}
    return {"have": [s for s in wanted if s in mine], "missing": [s for s in wanted if s not in mine]}


def cover_letter(job: Dict, profile: Dict, lang: Optional[str] = None, cv_text: str = "") -> str:
    """With cv_text (the CV chosen for this job) skills, role title and contact line come from that CV."""
    lang = lang or detect_language(job)
    facts = cv_facts(cv_text) if cv_text else {}
    profile = {**profile, "email": facts.get("email") or profile.get("email"),
               "phone": facts.get("phone") or profile.get("phone"),
               "current_title": profile.get("current_title") or facts.get("title", "")}
    title, company = job.get("title", "the role"), company_name(job)
    if normalize(company) in ("", "unknown"):
        company = "[COMPANY]"
    skills = job_skills(job, profile, cv_text)["have"] or [normalize(s) for s in profile.get("skills", [])][:4]
    skill_text = ", ".join(skills[:5]) if skills else "[2-3 SKILLS FROM THE JOB AD THAT YOU REALLY HAVE]"
    years = profile.get("experience_years") or 0
    name = _ph(_first_name(profile), "YOUR NAME")
    contact = " | ".join(x for x in (profile.get("email"), profile.get("phone"), profile.get("linkedin_url"),
                                      profile.get("portfolio_url")) if x)
    current = profile.get("current_title") or ""
    if lang == "tr":
        who = f"{years} yıllık deneyime sahip {current}" if years and current else \
              (f"{current}" if current else "[MESLEĞİNİZ / DENEYİMİNİZ]")
        return (f"Sayın {company} İnsan Kaynakları Ekibi,\n\n"
                f"{title} pozisyonu için başvurumu iletmek isterim. {who} olarak, ilanda öne çıkan "
                f"{skill_text} konularında çalışma deneyimim bulunmaktadır.\n\n"
                f"[BU İŞE UYGUN 1-2 SOMUT BAŞARI VEYA PROJE YAZIN: ne yaptınız, sonuç ne oldu?]\n\n"
                f"{company} ekibine katkı sağlamaktan memnuniyet duyarım. Görüşme için uygun olduğum "
                f"zamanlarda sizinle iletişime geçebilirim.\n\n"
                f"Saygılarımla,\n{name}\n{contact}").strip()
    who = f"a {current} with {years} years of experience" if years and current else \
          (f"a {current}" if current else "[YOUR PROFESSION AND YEARS OF EXPERIENCE]")
    return (f"Dear {company} hiring team,\n\n"
            f"I'm writing to apply for the {title} position. As {who}, I have hands-on experience with "
            f"{skill_text}, which the job description highlights.\n\n"
            f"[ADD 1-2 CONCRETE ACHIEVEMENTS OR PROJECTS RELEVANT TO THIS ROLE: what you did and the result.]\n\n"
            f"I would be glad to contribute to {company} and would welcome the chance to discuss how I can help.\n\n"
            f"Kind regards,\n{name}\n{contact}").strip()


def cv_tips(job: Dict, profile: Dict, cv_text: str = "") -> Dict[str, List[str]]:
    """Keyword gaps. 'add_if_true' are skills the job names that are not in the CV/profile: only add what's real."""
    skills = job_skills(job, profile)
    cv_norm = " " + normalize(cv_text or "") + " "
    in_cv = [s for s in skills["missing"] if cv_text and re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9])", cv_norm)]
    gaps = [s for s in skills["missing"] if s not in in_cv]
    return {"strengths": skills["have"] + in_cv, "add_if_true": gaps}


# ---------------------------------------------------------------- saved answers
DEFAULT_QUESTIONS = [
    ("salary", "Salary expectation", "Maaş beklentisi"),
    ("notice", "Notice period / earliest start date", "İhbar süresi / işe başlama tarihi"),
    ("permit", "Work permit / right to work", "Çalışma izni"),
    ("why_company", "Why do you want to work here?", "Neden bu şirkette çalışmak istiyorsunuz?"),
    ("strengths", "Your main strengths", "Güçlü yönleriniz"),
    ("relocation", "Willing to relocate / work on site?", "Taşınmaya / yerinde çalışmaya açık mısınız?"),
    ("languages", "Languages you speak", "Bildiğiniz yabancı diller"),
    ("portfolio", "Portfolio / links", "Portföy / bağlantılar"),
]


class AnswerTemplates:
    """Reusable answers to questions every application asks. Blank until the user writes them."""

    def __init__(self, path: Path = ANSWERS_FILE):
        self.path = Path(path)
        try:
            self.answers: Dict[str, str] = json.loads(self.path.read_text())
        except (OSError, ValueError):
            self.answers = {}

    def get(self, key: str) -> str:
        return self.answers.get(key, "")

    def set(self, key: str, text: str):
        self.answers[key] = text
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.answers, indent=2, ensure_ascii=False))
        tmp.replace(self.path)


# ---------------------------------------------------------------- follow-up email
def followup_email(application: Dict, profile: Dict, lang: str = "en", today: Optional[date] = None) -> Dict[str, str]:
    today = today or date.today()
    title, company = application.get("job_title", "the position"), application.get("company") or "[COMPANY]"
    applied = str(application.get("applied_date") or "")[:10]
    when = applied
    try:
        days = (today - date.fromisoformat(applied)).days
    except ValueError:
        days = None
    name = _ph(_first_name(profile), "YOUR NAME")
    contact = " | ".join(x for x in (profile.get("email"), profile.get("phone")) if x)
    if lang == "tr":
        ago = f"{when} tarihinde" if when else "yakın zamanda"
        subject = f"{title} başvurusu hakkında"
        body = (f"Merhaba,\n\n{ago} {title} pozisyonuna başvurdum. Başvurumun durumu hakkında bilgi alabilir miyim? "
                f"Sürece dair ek bir bilgiye veya belgeye ihtiyacınız olursa memnuniyetle sağlarım.\n\n"
                f"İlginiz için teşekkür ederim.\n\nSaygılarımla,\n{name}\n{contact}")
    else:
        ago = f"on {when}" if when else "recently"
        subject = f"Following up on my {title} application"
        body = (f"Hello,\n\nI applied for the {title} position at {company} {ago} and wanted to check on the status "
                f"of my application. I'm still very interested in the role and happy to provide anything else you need.\n\n"
                f"Thank you for your time.\n\nKind regards,\n{name}\n{contact}")
    return {"subject": subject, "body": body.strip(), "days_since_applied": days if days is not None else ""}
