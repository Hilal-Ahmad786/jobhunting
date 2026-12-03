#!/usr/bin/env python3
"""
Pattern Analyzer — finds rejection patterns and actionable insights.

Adapted from career-ops patterns mode. Analyzes your application history
to surface what's working (archetypes, remote policy, score ranges) and
what's wasting time (geo-restricted roles, low-score applications, etc.)

Requires at least 5 applications with a status beyond 'applied'.
"""

import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class FunnelStage:
    name: str
    count: int
    pct_of_total: float


@dataclass
class ScoreComparison:
    outcome_group: str    # "positive", "negative", "self_filtered", "pending"
    avg_score: float
    min_score: float
    max_score: float
    count: int


@dataclass
class ArchetypeBreakdown:
    archetype: str
    total: int
    positive: int
    negative: int
    self_filtered: int
    conversion_rate: float


@dataclass
class Recommendation:
    impact: str           # "HIGH", "MEDIUM", "LOW"
    action: str
    reasoning: str


@dataclass
class PatternReport:
    generated_at: str
    total_applications: int
    date_range: str

    funnel: List[FunnelStage] = field(default_factory=list)
    score_comparison: List[ScoreComparison] = field(default_factory=list)
    archetype_breakdown: List[ArchetypeBreakdown] = field(default_factory=list)
    top_blockers: List[Dict[str, Any]] = field(default_factory=list)
    remote_policy_patterns: List[Dict[str, Any]] = field(default_factory=list)
    tech_stack_gaps: List[Dict[str, Any]] = field(default_factory=list)
    recommended_score_floor: float = 3.5
    recommendations: List[Recommendation] = field(default_factory=list)

    def to_markdown(self) -> str:
        lines = [
            f"# Pattern Analysis — {self.generated_at[:10]}",
            "",
            f"**Applications analyzed:** {self.total_applications}",
            f"**Date range:** {self.date_range}",
            "",
            "---",
            "",
            "## Conversion Funnel",
            "",
            "| Stage | Count | % |",
            "|-------|-------|---|",
        ]
        for stage in self.funnel:
            lines.append(f"| {stage.name} | {stage.count} | {stage.pct_of_total:.0f}% |")

        lines += [
            "",
            "## Score vs Outcome",
            "",
            "| Outcome | Avg Score | Min | Max | Count |",
            "|---------|-----------|-----|-----|-------|",
        ]
        for s in self.score_comparison:
            lines.append(f"| {s.outcome_group} | {s.avg_score:.1f}/5 | {s.min_score:.1f} | {s.max_score:.1f} | {s.count} |")

        if self.archetype_breakdown:
            lines += [
                "",
                "## Archetype Performance",
                "",
                "| Archetype | Total | Positive | Negative | Conversion |",
                "|-----------|-------|----------|----------|------------|",
            ]
            for ab in self.archetype_breakdown:
                lines.append(f"| {ab.archetype} | {ab.total} | {ab.positive} | {ab.negative} | {ab.conversion_rate:.0f}% |")

        if self.top_blockers:
            lines += [
                "",
                "## Top Blockers",
                "",
                "| Blocker | Frequency |",
                "|---------|-----------|",
            ]
            for b in self.top_blockers:
                lines.append(f"| {b['blocker']} | {b['count']} ({b['pct']:.0f}%) |")

        if self.tech_stack_gaps:
            lines += [
                "",
                "## Tech Stack Gaps",
                "",
                "| Skill | Times Missing |",
                "|-------|---------------|",
            ]
            for g in self.tech_stack_gaps[:10]:
                lines.append(f"| {g['skill']} | {g['count']} |")

        lines += [
            "",
            f"## Recommended Score Floor",
            "",
            f"Based on your data, **{self.recommended_score_floor}/5** is the minimum score worth applying to.",
            "",
            "## Recommendations",
            "",
        ]
        for i, rec in enumerate(self.recommendations, 1):
            lines.append(f"{i}. **[{rec.impact}]** {rec.action}")
            lines.append(f"   {rec.reasoning}")
            lines.append("")

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Outcome classification
# ---------------------------------------------------------------------------

POSITIVE_STATUSES = {"applied", "responded", "interview", "interview_scheduled",
                     "interviewed", "offer_received", "offer", "accepted"}
NEGATIVE_STATUSES = {"rejected", "withdrawn", "discarded"}
SELF_FILTERED_STATUSES = {"skip", "draft"}  # draft = evaluated but not applied


def classify_outcome(status: str) -> str:
    s = status.lower()
    if s in POSITIVE_STATUSES:
        return "positive"
    if s in NEGATIVE_STATUSES:
        return "negative"
    if s in SELF_FILTERED_STATUSES:
        return "self_filtered"
    return "pending"


# ---------------------------------------------------------------------------
# Main analyzer
# ---------------------------------------------------------------------------

class PatternAnalyzer:
    """
    Analyzes application history to find patterns and generate recommendations.

    Input: list of dicts with keys:
        status, evaluation_score, archetype, is_remote, notes, applied_date, title, source
    """

    MIN_APPLICATIONS = 5

    def __init__(self, applications: List[Dict[str, Any]]):
        self.apps = applications
        self._actionable = [
            a for a in applications
            if classify_outcome(a.get("status", "")) != "pending"
        ]

    def analyze(self) -> PatternReport:
        if len(self._actionable) < self.MIN_APPLICATIONS:
            raise ValueError(
                f"Not enough data — {len(self._actionable)}/{self.MIN_APPLICATIONS} "
                "applications have progressed beyond evaluation."
            )

        now = datetime.now().strftime("%Y-%m-%d")
        dates = [a.get("applied_date", "") for a in self.apps if a.get("applied_date")]
        date_range = f"{min(dates)} to {max(dates)}" if dates else "unknown"

        report = PatternReport(
            generated_at=now,
            total_applications=len(self.apps),
            date_range=date_range,
        )

        report.funnel = self._build_funnel()
        report.score_comparison = self._score_comparison()
        report.archetype_breakdown = self._archetype_breakdown()
        report.top_blockers = self._top_blockers()
        report.remote_policy_patterns = self._remote_patterns()
        report.tech_stack_gaps = self._tech_gaps()
        report.recommended_score_floor = self._score_floor()
        report.recommendations = self._recommendations(report)

        return report

    # ------------------------------------------------------------------

    def _build_funnel(self) -> List[FunnelStage]:
        stage_order = [
            ("Evaluated", lambda a: True),
            ("Applied", lambda a: classify_outcome(a.get("status", "")) in ("positive", "negative")),
            ("Responded", lambda a: a.get("status", "").lower() in ("responded", "interview", "interview_scheduled", "interviewed", "offer_received", "offer", "accepted")),
            ("Interview", lambda a: a.get("status", "").lower() in ("interview", "interview_scheduled", "interviewed", "offer_received", "offer", "accepted")),
            ("Offer", lambda a: a.get("status", "").lower() in ("offer_received", "offer", "accepted")),
        ]
        total = len(self.apps)
        stages = []
        for name, pred in stage_order:
            count = sum(1 for a in self.apps if pred(a))
            stages.append(FunnelStage(
                name=name,
                count=count,
                pct_of_total=(count / total * 100) if total else 0,
            ))
        return stages

    def _score_comparison(self) -> List[ScoreComparison]:
        groups = defaultdict(list)
        for a in self.apps:
            outcome = classify_outcome(a.get("status", ""))
            score = a.get("evaluation_score") or a.get("match_score")
            if score is not None:
                # Normalise to 1-5 scale
                if score > 5:
                    score = score / 20  # 100-scale to 5-scale
                groups[outcome].append(float(score))

        result = []
        for group, scores in groups.items():
            result.append(ScoreComparison(
                outcome_group=group,
                avg_score=round(sum(scores) / len(scores), 1),
                min_score=round(min(scores), 1),
                max_score=round(max(scores), 1),
                count=len(scores),
            ))
        return result

    def _archetype_breakdown(self) -> List[ArchetypeBreakdown]:
        arches = defaultdict(lambda: {"total": 0, "positive": 0, "negative": 0, "self_filtered": 0})
        for a in self.apps:
            arch = a.get("archetype") or a.get("job_type") or "Unknown"
            outcome = classify_outcome(a.get("status", ""))
            arches[arch]["total"] += 1
            if outcome in arches[arch]:
                arches[arch][outcome] += 1

        result = []
        for arch, counts in arches.items():
            total = counts["total"]
            positive = counts["positive"]
            conversion = (positive / total * 100) if total else 0
            result.append(ArchetypeBreakdown(
                archetype=arch,
                total=total,
                positive=positive,
                negative=counts["negative"],
                self_filtered=counts["self_filtered"],
                conversion_rate=round(conversion, 1),
            ))

        # Sort by conversion rate descending
        return sorted(result, key=lambda x: x.conversion_rate, reverse=True)

    def _top_blockers(self) -> List[Dict]:
        blocker_counts = defaultdict(int)
        total = len(self._actionable)

        blocker_keywords = {
            "geo_restricted": ["us only", "usa only", "canada only", "uk only", "eu only", "must be based"],
            "visa_required": ["visa", "sponsorship required", "citizen only", "work authorization"],
            "seniority_mismatch": ["senior required", "10+ years", "15+ years", "staff level required"],
            "stack_mismatch": ["java required", ".net required", "php required", "ruby required"],
            "onsite_required": ["onsite", "on-site", "in-office required", "no remote"],
        }

        for app in self._actionable:
            notes = (app.get("notes") or "").lower()
            desc = (app.get("description") or "").lower()
            text = notes + " " + desc
            for blocker, keywords in blocker_keywords.items():
                if any(kw in text for kw in keywords):
                    blocker_counts[blocker] += 1

        result = []
        for blocker, count in sorted(blocker_counts.items(), key=lambda x: x[1], reverse=True):
            result.append({
                "blocker": blocker.replace("_", " ").title(),
                "count": count,
                "pct": (count / total * 100) if total else 0,
            })
        return result

    def _remote_patterns(self) -> List[Dict]:
        buckets = defaultdict(lambda: {"total": 0, "positive": 0, "negative": 0})
        for a in self.apps:
            is_remote = a.get("is_remote") or a.get("remote")
            is_hybrid = a.get("is_hybrid") or a.get("hybrid")
            if is_remote:
                bucket = "Remote"
            elif is_hybrid:
                bucket = "Hybrid"
            else:
                bucket = "On-site"
            outcome = classify_outcome(a.get("status", ""))
            buckets[bucket]["total"] += 1
            if outcome in ("positive",):
                buckets[bucket]["positive"] += 1
            elif outcome == "negative":
                buckets[bucket]["negative"] += 1

        result = []
        for bucket, counts in buckets.items():
            total = counts["total"]
            pos = counts["positive"]
            result.append({
                "remote_policy": bucket,
                "total": total,
                "positive": pos,
                "conversion": round((pos / total * 100), 1) if total else 0,
            })
        return sorted(result, key=lambda x: x["conversion"], reverse=True)

    def _tech_gaps(self) -> List[Dict]:
        gap_counts = defaultdict(int)
        for a in self._actionable:
            if classify_outcome(a.get("status", "")) == "negative":
                gaps = a.get("missing_skills") or []
                if isinstance(gaps, str):
                    try:
                        gaps = json.loads(gaps)
                    except Exception:
                        gaps = [gaps]
                for g in gaps:
                    gap_counts[g.lower()] += 1

        result = [{"skill": skill, "count": count}
                  for skill, count in sorted(gap_counts.items(), key=lambda x: x[1], reverse=True)]
        return result[:15]

    def _score_floor(self) -> float:
        """Find the minimum score that yielded positive outcomes."""
        positive_scores = [
            a.get("evaluation_score") or a.get("match_score") or 0
            for a in self._actionable
            if classify_outcome(a.get("status", "")) == "positive"
        ]
        if not positive_scores:
            return 3.5
        # Normalise
        positive_scores = [s / 20 if s > 5 else s for s in positive_scores]
        return round(min(positive_scores), 1)

    def _recommendations(self, report: PatternReport) -> List[Recommendation]:
        recs = []

        # 1. Geo-restriction
        geo = next((b for b in report.top_blockers if "Geo" in b["blocker"]), None)
        if geo and geo["pct"] > 20:
            recs.append(Recommendation(
                impact="HIGH",
                action="Filter out geo-restricted roles (US/Canada-only, etc.)",
                reasoning=f"{geo['pct']:.0f}% of applications are blocked by geo-restriction. Add 'US only', 'visa' to your negative keywords.",
            ))

        # 2. Score floor
        no_positive_below = report.recommended_score_floor
        recs.append(Recommendation(
            impact="HIGH",
            action=f"Set minimum score floor at {no_positive_below}/5",
            reasoning=f"No positive outcomes recorded below {no_positive_below}/5. Stop applying below this threshold.",
        ))

        # 3. Best archetype
        if report.archetype_breakdown:
            best = report.archetype_breakdown[0]
            if best.conversion_rate > 30:
                recs.append(Recommendation(
                    impact="MEDIUM",
                    action=f"Double down on '{best.archetype}' archetype roles",
                    reasoning=f"Your best-converting archetype ({best.conversion_rate:.0f}% conversion). Prioritise these over others.",
                ))

        # 4. Remote policy
        best_remote = max(report.remote_policy_patterns, key=lambda x: x["conversion"], default=None)
        if best_remote and best_remote["conversion"] > 40:
            recs.append(Recommendation(
                impact="MEDIUM",
                action=f"Prioritise {best_remote['remote_policy']} roles",
                reasoning=f"{best_remote['remote_policy']} roles converting at {best_remote['conversion']:.0f}% — your sweet spot.",
            ))

        # 5. Tech gaps
        if report.tech_stack_gaps:
            top_gap = report.tech_stack_gaps[0]
            recs.append(Recommendation(
                impact="LOW",
                action=f"Address '{top_gap['skill']}' skills gap",
                reasoning=f"Most common missing skill in rejections. A 2-week project demonstrating this could close the gap.",
            ))

        return recs[:5]
