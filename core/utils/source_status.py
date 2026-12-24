"""Turn raw scraper error strings into a per-source "what happened and what to do" list."""
import re
from collections import OrderedDict
from typing import Dict, List

RULES = [
    ("no_key", r"not set|api key|missing key|no key", "No API key set",
     "Add the free key in Settings \u2192 API keys."),
    ("blocked", r"403|forbidden|captcha|cloudflare|access denied|blocked|429|too many requests|rate.?limit",
     "The site blocked the request", "Wait a few hours, switch network/VPN, or use the Chrome extension on that site."),
    ("network", r"timed? ?out|timeout|connection|network|dns|ssl|resolve", "Network problem",
     "Check your internet connection and try again."),
    ("extension", r"extension", "Needs the Chrome extension",
     "Open the site in Chrome with the extension on and send the jobs from there."),
    ("no_results", r"no live listings|sample|no results|no jobs|no index", "Nothing found",
     "Try broader keywords or another place."),
    ("parse", r"parse|json|unreadable|invalid", "The site changed its format",
     "Nothing to do on your side; this source may need an update."),
]


def classify(error: str) -> Dict[str, str]:
    source, _, message = error.partition(": ")
    if not message or len(source) > 40:
        source, message = "Search", error
    for kind, pattern, title, advice in RULES:
        if re.search(pattern, message, re.I):
            return {"source": source.strip(), "kind": kind, "problem": title, "advice": advice,
                    "detail": message.strip()[:200]}
    return {"source": source.strip(), "kind": "other", "problem": "Something went wrong",
            "advice": "Try again later.", "detail": message.strip()[:200]}


def summarize(errors: List[str]) -> List[Dict[str, str]]:
    """One row per (source, kind), in first-seen order."""
    rows: "OrderedDict[tuple, Dict[str, str]]" = OrderedDict()
    for error in errors or []:
        row = classify(str(error))
        rows.setdefault((row["source"], row["kind"]), row)
    return list(rows.values())


def short_status(errors: List[str]) -> str:
    rows = summarize(errors)
    if not rows:
        return ""
    names = {r["source"] for r in rows}
    kinds = {}
    for r in rows:
        kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
    label = {"blocked": "blocked", "no_key": "need a key", "network": "had network trouble",
             "extension": "need the extension", "no_results": "found nothing", "parse": "changed format",
             "other": "had problems"}
    parts = [f"{n} {label[k]}" for k, n in kinds.items()]
    return f"{len(names)} source{'s' if len(names) != 1 else ''}: " + ", ".join(parts) + " \u2013 click here for details"
