"""Nudge match scores using what the user approved / saved / skipped in the review inbox.

Computed fresh from the decision history every time (so Undo just works), needs a minimum number of
observations per word, and never moves a score more than +-MAX_SHIFT. Skips made because of location or the
employer don't count against the *title* words.
"""
import re
from collections import Counter
from typing import Dict, List, Tuple

from core.utils.job_matcher import GENERIC
from core.utils.location_data import normalize

MAX_SHIFT = 10
MIN_SAMPLES = 3
IGNORE_REASONS = {"wrong_location", "bad_company"}


def _tokens(title: str) -> List[str]:
    return list({t for t in re.split(r"[^a-z0-9+#.]+", normalize(title)) if len(t) > 2 and t not in GENERIC})


class LearnedPreferences:
    def __init__(self, decisions: Dict[str, Dict]):
        self.positive: Counter = Counter()
        self.negative: Counter = Counter()
        for entry in decisions.values():
            if entry.get("alias"):
                continue
            status, reason = entry.get("status"), entry.get("reason", "")
            if status in ("approved", "saved"):
                target = self.positive
            elif status == "skipped" and reason not in IGNORE_REASONS:
                target = self.negative
            else:
                continue
            for token in _tokens(entry.get("title", "")):
                target[token] += 1

    def adjust(self, job: Dict) -> Tuple[int, str]:
        """(delta in points, human reason or '')."""
        parts = []
        for token in _tokens(job.get("title", "")):
            n = self.positive[token] + self.negative[token]
            if n >= MIN_SAMPLES:
                parts.append((self.positive[token] - self.negative[token]) / (n + 2))
        if not parts:
            return 0, ""
        delta = max(-MAX_SHIFT, min(MAX_SHIFT, round(sum(parts) / len(parts) * MAX_SHIFT * 1.6)))
        if delta == 0:
            return 0, ""
        verb = "approved/saved" if delta > 0 else "skipped"
        return delta, f"{'+' if delta > 0 else ''}{delta} from your past choices (you often {verb} similar titles)"
