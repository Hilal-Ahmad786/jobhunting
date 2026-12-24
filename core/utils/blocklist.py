"""Companies and title keywords the user never wants to see."""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from core.utils.location_data import normalize

BLOCKLIST_FILE = Path("data/blocklist.json")
# Placeholder employers - blocking these would hide every anonymous posting
PROTECTED = {"", "unknown", "upwork client", "confidential", "anonymous", "n/a"}


def company_name(job: Dict) -> str:
    c = job.get("company", {})
    return (c.get("name", "") if isinstance(c, dict) else str(c or "")).strip()


class Blocklist:
    def __init__(self, path: Path = BLOCKLIST_FILE):
        self.path = Path(path)
        self.companies: List[str] = []
        self.keywords: List[str] = []
        try:
            raw = json.loads(self.path.read_text())
            self.companies = [str(x) for x in raw.get("companies", [])]
            self.keywords = [str(x) for x in raw.get("keywords", [])]
        except (OSError, ValueError, AttributeError):
            pass

    # ------------------------------------------------------------ editing
    def add_company(self, name: str) -> bool:
        name = (name or "").strip()
        if normalize(name) in PROTECTED or self._has(self.companies, name):
            return False
        self.companies.append(name)
        self.save()
        return True

    def add_keyword(self, word: str) -> bool:
        word = (word or "").strip()
        if len(normalize(word)) < 2 or self._has(self.keywords, word):
            return False
        self.keywords.append(word)
        self.save()
        return True

    def remove(self, kind: str, value: str):
        items = self.companies if kind == "company" else self.keywords
        items[:] = [x for x in items if normalize(x) != normalize(value)]
        self.save()

    @staticmethod
    def _has(items: List[str], value: str) -> bool:
        return normalize(value) in {normalize(x) for x in items}

    # ------------------------------------------------------------ matching
    def reason(self, job: Dict) -> Optional[str]:
        """Why the job is blocked, or None. Keywords match whole words/phrases, so 'intern' does not
        hide 'Internal Tools Developer' or 'International Sales'."""
        company = normalize(company_name(job))
        if company not in PROTECTED:
            for blocked in self.companies:
                if normalize(blocked) == company:
                    return f"Company blocked: {blocked}"
        title = " " + normalize(job.get("title", "")) + " "
        for word in self.keywords:
            key = normalize(word)
            if key and re.search(rf"(?<![a-z0-9]){re.escape(key)}(?![a-z0-9])", title):
                return f"Keyword blocked: {word}"
        return None

    def is_blocked(self, job: Dict) -> bool:
        return self.reason(job) is not None

    def filter(self, jobs: List[Dict]) -> List[Dict]:
        return [j for j in jobs if not self.is_blocked(j)]

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"companies": self.companies, "keywords": self.keywords},
                                  indent=2, ensure_ascii=False))
        tmp.replace(self.path)
