"""CV library: a folder of role-specific CVs (PDF + Word, grouped by language) and a picker for the best one per job.

Expected layout (what the user already has):
    <root>/PDF/English/01_Name_CV_Civil_Engineer.pdf      <root>/Word/English/01_Name_CV_Civil_Engineer.docx
    <root>/PDF/Turkish/17_...   <root>/PDF/German/24_...
Offline only. The CV files are read, never copied or uploaded; the folder lives outside the git repository.
"""
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from core.utils.location_data import normalize

PREFS_FILE = Path("data/preferences.json")
LANGS = {"English": "en", "Turkish": "tr", "German": "de"}
_DEFAULT_DIRS = ("../hilaldoc/CVS/Hilal_Ahmad_CVs", "my_documents/cvs", "my_documents")

# Words that mean the same thing in the three CV languages: both sides are folded onto one concept token.
_CONCEPTS = {
    "civil": ("civil", "insaat", "bauingenieur", "bau", "construction", "santiye", "yapi", "structural", "statik"),
    "engineer": ("engineer", "muhendis", "muhendisi", "ingenieur", "engineering", "muhendislik"),
    "autocad": ("autocad", "drafter", "cizer", "cizeri", "ressam", "bauzeichner", "drafting", "cad"),
    "developer": ("developer", "gelistirici", "entwickler", "programmer", "yazilim", "software", "webentwickler",
                  "frontend", "backend", "fullstack", "web"),
    "seo": ("seo", "sem", "search"),
    "marketing": ("marketing", "pazarlama", "marketer", "ads", "social"),
    "ecommerce": ("ecommerce", "eticaret", "shopify", "woocommerce", "ikas", "magaza", "shop"),
    "translator": ("translator", "interpreter", "tercuman", "cevirmen", "ceviri", "translation", "uebersetzer",
                   "dolmetscher", "localization", "subtitle"),
    "ai": ("ai", "yapay", "zeka", "automation", "otomasyon", "python", "bot", "scraping", "chatbot"),
    "ngo": ("ngo", "meal", "wash", "humanitarian", "insani", "yardim", "relief", "shelter", "unhcr", "monitoring",
            "evaluation"),
    "manager": ("manager", "coordinator", "koordinator", "koordinatoru", "yonetici", "yoneticisi", "project", "proje",
                "projektmanager"),
    "sales": ("sales", "business", "development", "satis", "export", "ihracat", "vertrieb"),
    "content": ("content", "writer", "editor", "icerik", "copywriter", "editorial"),
    "research": ("research", "academic", "concrete", "beton", "arastirma", "phd", "thesis"),
}
_GENERIC = {"engineer": 0.4, "developer": 0.6, "manager": 0.6, "marketing": 0.8}   # appear in many roles: count less
_TOKEN_TO_CONCEPT = {tok: concept for concept, toks in _CONCEPTS.items() for tok in toks}
_STOP = {"hilal", "ahmad", "cv", "and", "the", "for", "with", "of", "in", "at", "a", "an", "to", "ve", "ile", "bir",
         "und", "der", "die", "das", "m", "w", "d", "f"}
_DE_MARK = re.compile(r"\b(m/w/d|w/m/d|stelle|entwickler|ingenieur|aufgaben|wir suchen|mitarbeiter)\b", re.I)


def _tokens(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9+#]+", normalize(text)) if t not in _STOP and len(t) > 1]


def _compact(text: str) -> str:
    return "".join(_tokens(text))


def _concepts(text: str) -> set:
    toks = _tokens(text)
    found = {_TOKEN_TO_CONCEPT[t] for t in toks if t in _TOKEN_TO_CONCEPT}
    if "software" in toks or "yazilim" in toks:
        found.discard("engineer")        # "Software Engineer" is a developer role, not an engineering-degree one
    return found


def job_language(job: Dict) -> str:
    from core.utils.application_kit import detect_language
    text = f"{job.get('title', '')} {str(job.get('description', ''))[:600]}"
    if _DE_MARK.search(text):
        return "de"
    return detect_language(job)


@dataclass
class CV:
    number: int
    language: str            # en / tr / de
    role: str                # "Civil Engineer"
    pdf: Optional[Path] = None
    docx: Optional[Path] = None
    text: str = ""
    headline: str = ""       # the line under the name, e.g. "Full-Stack Developer | React, Next.js, Node.js"
    concepts: set = field(default_factory=set)

    @property
    def label(self) -> str:
        lang = {"en": "English", "tr": "Türkçe", "de": "Deutsch"}[self.language]
        return f"{self.number:02d} · {self.role} ({lang})"

    @property
    def best_file(self) -> Optional[Path]:
        return self.pdf or self.docx


@dataclass
class Match:
    cv: CV
    score: float
    why: List[str]


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    except Exception:    # noqa: BLE001 - fall back to the poppler tool, else give up quietly
        import shutil
        import subprocess
        exe = shutil.which("pdftotext")
        if exe:
            try:
                return subprocess.run([exe, str(path), "-"], capture_output=True, text=True, timeout=30).stdout
            except (OSError, subprocess.SubprocessError):
                pass
    return ""


def _read_docx(path: Path) -> str:
    try:
        import docx
        d = docx.Document(str(path))
        return "\n".join(p.text for p in d.paragraphs)
    except Exception:    # noqa: BLE001
        return ""


def find_library_dir() -> Optional[Path]:
    """Folder from preferences (cv_library_dir), else the first default location that exists."""
    try:
        saved = json.loads(PREFS_FILE.read_text()).get("cv_library_dir")
    except (OSError, ValueError):
        saved = None
    for cand in ([saved] if saved else []) + list(_DEFAULT_DIRS):
        p = Path(cand).expanduser()
        if p.is_dir() and ((p / "PDF").is_dir() or (p / "Word").is_dir() or any(p.glob("*.pdf"))):
            return p.resolve()
    return None


def save_library_dir(path: str, prefs_file: Path = PREFS_FILE):
    try:
        prefs = json.loads(prefs_file.read_text())
    except (OSError, ValueError):
        prefs = {}
    prefs["cv_library_dir"] = str(path)
    prefs_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = prefs_file.with_suffix(".tmp")
    tmp.write_text(json.dumps(prefs, indent=2, ensure_ascii=False))
    tmp.replace(prefs_file)
    try:
        prefs_file.chmod(0o600)
    except OSError:
        pass


class CVLibrary:
    def __init__(self, root: Optional[Path] = None):
        self.root = Path(root) if root else find_library_dir()
        self.cvs: List[CV] = []
        if self.root:
            self._scan()

    # ------------------------------------------------------------ loading
    def _scan(self):
        by_key: Dict[tuple, CV] = {}
        files = []
        for kind, ext in (("PDF", ".pdf"), ("Word", ".docx")):
            base = self.root / kind
            if base.is_dir():
                files += [(f, ext) for f in base.rglob(f"*{ext}")]
        if not files:    # flat folder of files
            files = [(f, f.suffix.lower()) for f in self.root.glob("*") if f.suffix.lower() in (".pdf", ".docx")]
        for f, ext in sorted(files):
            if f.name.startswith(("~", ".")):
                continue
            m = re.match(r"(\d+)_", f.name)
            if not m:
                continue
            number = int(m.group(1))
            lang = LANGS.get(f.parent.name, "en")
            cv = by_key.setdefault((number, lang), CV(number, lang, self._role_from(f.stem)))
            if ext == ".pdf":
                cv.pdf = f
            else:
                cv.docx = f
        for cv in by_key.values():
            cv.text = _read_pdf(cv.pdf) if cv.pdf else _read_docx(cv.docx) if cv.docx else ""
            lines = [ln.strip() for ln in cv.text.splitlines() if ln.strip()]
            cv.headline = lines[1] if len(lines) > 1 else ""
            cv.concepts = _concepts(f"{cv.role} {cv.headline.split('|')[0]}")
        self.cvs = sorted(by_key.values(), key=lambda c: (c.number, c.language))

    @staticmethod
    def _role_from(stem: str) -> str:
        role = re.sub(r"^\d+_", "", stem)
        role = re.sub(r"^.*?_CV_", "", role)   # drop "Hilal_Ahmad_CV_"
        return role.replace("_", " ").strip()

    # ------------------------------------------------------------ lookup
    def __len__(self):
        return len(self.cvs)

    def by_language(self, lang: str) -> List[CV]:
        return [c for c in self.cvs if c.language == lang]

    def best_for(self, job: Dict, top: int = 3) -> List[Match]:
        """Rank CVs for a job: role words in the title count most, CV body vs ad text next, then ad language."""
        if not self.cvs or not job:
            return []
        title_concepts = _concepts(job.get("title", ""))
        title_tokens = set(_tokens(job.get("title", "")))
        ad_tokens = set(_tokens(str(job.get("description", ""))[:3000])) - title_tokens
        ad_concepts = _concepts(str(job.get("description", ""))[:1500]) - title_concepts
        lang = job_language(job)
        cv_tokens_of = {id(cv): set(_tokens(cv.text[:1500])) for cv in self.cvs}   # headline, about, skills
        n = len(self.cvs)
        idf = {t: math.log((n + 1) / (1 + sum(t in toks for toks in cv_tokens_of.values()))) + 0.05
               for t in title_tokens | ad_tokens}
        total_idf = sum(idf.values())
        out: List[Match] = []
        for cv in self.cvs:
            score, why = 0.0, []
            hit = title_concepts & cv.concepts
            if hit:
                w = lambda cs: sum(_GENERIC.get(c, 1.0) for c in cs)       # noqa: E731
                score += 10 * w(hit) / max(w(title_concepts), 0.1) + 2 * w(hit)
                why.append("role: " + ", ".join(sorted(hit)))
            if cv.concepts and not hit and title_concepts:
                score -= 3                                    # CV is about something else than the title
            role_tokens = set(_tokens(cv.role))
            if title_tokens:
                cover = len(title_tokens & role_tokens) / len(title_tokens)
                score += 6 * cover
                if "".join(sorted(title_tokens)) == "".join(sorted(role_tokens)) or \
                        _compact(cv.role) in _compact(job.get("title", "")) or _compact(job.get("title", "")) in _compact(cv.role):
                    score += 4
                    why.append("title matches this CV")
            ad_hit = ad_concepts & cv.concepts
            if ad_hit:
                score += 1.5 * len(ad_hit)
            shared = (title_tokens | ad_tokens) & cv_tokens_of[id(cv)]
            if shared and total_idf:
                score += 8.0 * sum(idf[t] for t in shared) / total_idf   # rare words count, words every CV has don't
                why.append("keywords: " + ", ".join(sorted(shared, key=lambda t: -idf[t])[:4]))
            if cv.language == lang:
                score += 6
                why.append({"en": "English ad", "tr": "Turkish ad", "de": "German ad"}[lang])
            elif lang == "de" and cv.language == "en":
                score += 1                                    # no German CV for this role: English is the fallback
            out.append(Match(cv, round(score, 1), why))
        out.sort(key=lambda m: (-m.score, m.cv.number))
        return out[:top]
