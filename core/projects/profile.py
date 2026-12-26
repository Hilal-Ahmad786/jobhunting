"""What the agency sells, and how a project lead is scored against it (explainable, free, no AI calls)."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

PROFILE_FILE = Path("data/project_profile.json")

# service -> (weight 0..1, keywords). Matched as whole words / phrases, case-insensitive.
SERVICES: Dict[str, Tuple[float, List[str]]] = {
    "Web development": (1.0, ["website", "web app", "web application", "landing page", "react", "next.js", "nextjs",
                              "node.js", "nodejs", "typescript", "full stack", "full-stack", "frontend", "front-end",
                              "wordpress", "web development", "web developer", "php", "laravel", "django"]),
    "E-commerce": (1.0, ["ecommerce", "e-commerce", "online store", "shopify", "woocommerce", "opencart", "ikas",
                         "magento", "prestashop", "marketplace", "trendyol", "amazon store"]),
    "SEO": (0.9, ["seo", "search engine optimization", "technical seo", "link building", "keyword research",
                  "google search console", "on-page"]),
    "Ads & analytics": (0.9, ["google ads", "adwords", "ppc", "meta ads", "facebook ads", "ga4", "google analytics",
                              "tag manager", "conversion tracking", "performance marketing"]),
    "Chatbots & AI": (1.0, ["chatbot", "whatsapp bot", "ai agent", "llm", "openai", "gpt", "claude", "rag",
                            "voice agent", "conversational", "telegram bot"]),
    "Automation": (0.9, ["automation", "n8n", "zapier", "make.com", "workflow", "scraper", "scraping", "python script",
                         "api integration", "crm integration", "web scraping"]),
    "Mobile apps": (0.7, ["mobile app", "ios app", "android app", "react native", "flutter"]),
}

# Work the agency does not want: wrong skill, low value, or risky.
AVOID = ["adult", "porn", "escort", "casino", "gambling", "betting", "forex signal", "mlm", "essay", "homework",
         "assignment help", "data entry", "typing job", "captcha", "fake review", "followers", "bot traffic",
         "logo design", "video editing", "voice over", "transcription", "translation only", "ghostwrit",
         "sales partner", "sales closer", "sales executive", "commission-based", "commission only", "lead generation",
         "client leads", "appointment setter", "cold call", "telemarketing", "bookkeeping", "accountant", "virtual assistant",
         "youtube channel", "tradingview", "customer support", "customer service", "social media manager", "content writer", "blog writer", "tutor"]

# Rough USD per unit (fixed table; budgets are only used to rank, not to quote).
USD: Dict[str, float] = {"USD": 1, "EUR": 1.08, "GBP": 1.27, "CAD": 0.74, "AUD": 0.66, "NZD": 0.6, "SGD": 0.74,
                         "HKD": 0.128, "CHF": 1.12, "INR": 0.012, "PKR": 0.0036, "AED": 0.272, "SAR": 0.267,
                         "TRY": 0.025, "SEK": 0.095, "NOK": 0.093, "DKK": 0.145, "PLN": 0.25, "BRL": 0.18,
                         "ZAR": 0.055, "MXN": 0.052, "PHP": 0.0175}
RICH_MARKETS = {"US", "GB", "UK", "CA", "AU", "DE", "NL", "CH", "SE", "NO", "DK", "AE", "SG", "IE", "FR", "BE", "AT",
                "NZ", "SA", "QA", "KW", "United States", "United Kingdom", "Canada", "Australia", "Germany",
                "Netherlands", "Switzerland", "Sweden", "Norway", "Denmark", "United Arab Emirates", "Singapore",
                "Ireland", "France", "Belgium", "Austria", "Saudi Arabia", "Qatar", "Kuwait", "Turkey"}


@dataclass
class ProjectProfile:
    min_usd: float = 150.0               # below this a fixed-price job isn't worth pitching
    min_score: int = 50                  # shown / alerted from here
    max_age_days: int = 14
    max_bids: int = 60                   # crowded jobs are rarely won
    extra_keywords: List[str] = field(default_factory=list)
    avoid: List[str] = field(default_factory=lambda: list(AVOID))
    disabled_services: List[str] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path = PROFILE_FILE) -> "ProjectProfile":
        try:
            raw = json.loads(Path(path).read_text())
            return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self, path: Path = PROFILE_FILE):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.__dict__, indent=2, ensure_ascii=False))


@dataclass
class Score:
    score: int
    services: List[str]
    reasons: List[str]
    skip: Optional[str] = None            # set when the lead must be hidden


def _has(text: str, kw: str) -> bool:
    return re.search(r"(?<![\w])" + re.escape(kw.lower()) + r"(?![\w])", text) is not None


def to_usd(amount: Optional[float], currency: str) -> Optional[float]:
    if amount is None:
        return None
    return float(amount) * USD.get((currency or "USD").upper(), 1.0)


def score_lead(lead: Dict, profile: ProjectProfile, now_ts: Optional[float] = None) -> Score:
    import time
    now_ts = now_ts or time.time()
    text = " ".join(str(lead.get(k) or "") for k in ("title", "description", "tags")).lower()
    for bad in profile.avoid:
        if _has(text, bad):
            return Score(0, [], [], skip=f"avoid-list: {bad}")

    hits: Dict[str, List[str]] = {}
    for service, (_w, kws) in SERVICES.items():
        if service in profile.disabled_services:
            continue
        found = [k for k in kws + profile.extra_keywords if _has(text, k)] if service == "Web development" else \
            [k for k in kws if _has(text, k)]
        if found:
            hits[service] = found
    title_text = (lead.get("title") or "").lower()
    if not hits:
        return Score(0, [], [], skip="no matching service")
    head = (title_text + " " + str(lead.get("tags") or "")).lower()
    distinct = {k for ks in hits.values() for k in ks}
    if len(distinct) < 2 and not any(_has(head, k) for ks in hits.values() for k in ks):
        return Score(0, list(hits), [], skip="weak match (one passing mention)")

    best = max(SERVICES[s][0] * (0.6 + 0.4 * min(len(k), 3) / 3 + (0.15 if any(_has(title_text, x) for x in k) else 0))
               for s, k in hits.items())
    fit = round(min(best, 1.0) * 50)
    reasons = [f"{s}: {', '.join(k[:4])}" for s, k in hits.items()]

    # budget (0-25)
    cur = lead.get("currency") or "USD"
    low, high = to_usd(lead.get("budget_min"), cur), to_usd(lead.get("budget_max"), cur)
    top = high or low
    if lead.get("budget_type") == "hourly" and top:
        top = top * 40                      # a short engagement
    if top is None:
        budget_pts = 8
        reasons.append("Budget not stated")
    elif top < profile.min_usd:
        return Score(0, list(hits), reasons, skip=f"budget ~${top:,.0f} below ${profile.min_usd:,.0f}")
    else:
        budget_pts = 10 if top < 400 else 16 if top < 1000 else 21 if top < 3000 else 25
        reasons.append(f"Budget up to ~${top:,.0f}")

    # competition (0-10)
    bids = lead.get("bids")
    comp_pts = 5
    if isinstance(bids, int):
        if bids > profile.max_bids:
            return Score(0, list(hits), reasons, skip=f"{bids} bids already")
        comp_pts = 10 if bids <= 5 else 7 if bids <= 15 else 4
        reasons.append(f"{bids} bids so far")

    # freshness (0-10)
    posted = lead.get("posted_ts")
    fresh_pts = 4
    if posted:
        age = (now_ts - float(posted)) / 86400
        if age > profile.max_age_days:
            return Score(0, list(hits), reasons, skip=f"{age:.0f} days old")
        fresh_pts = 10 if age <= 1 else 8 if age <= 3 else 6 if age <= 7 else 3
        reasons.append("Posted today" if age <= 1 else f"Posted {age:.0f} days ago")

    # client market (0-5)
    market_pts = 5 if (lead.get("country") or "") in RICH_MARKETS else 0
    if market_pts:
        reasons.append(f"Client in {lead['country']}")

    total = max(0, min(100, fit + budget_pts + comp_pts + fresh_pts + market_pts))
    return Score(total, list(hits), reasons)
