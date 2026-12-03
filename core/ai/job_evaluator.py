#!/usr/bin/env python3
"""
Job Evaluation Engine — borrowed from career-ops methodology.

Scores every job/freelance project on 6 dimensions (A-F) plus Block G
(posting legitimacy). Outputs a 1-5 global score with actionable commentary.

Works for both traditional jobs AND freelance projects (Upwork/Freelancer/Fiverr).
"""

import re
import json
import logging
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta

from core.database.models import Job, JobType, UserProfile

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Output data structures
# ---------------------------------------------------------------------------

@dataclass
class EvaluationBlock:
    name: str
    score: float          # 1.0 – 5.0
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class JobEvaluationResult:
    job_title: str
    company: str
    url: str
    evaluated_at: str

    # Blocks A-F
    block_a: EvaluationBlock = None   # Role summary / archetype
    block_b: EvaluationBlock = None   # CV match
    block_c: EvaluationBlock = None   # Level & strategy
    block_d: EvaluationBlock = None   # Comp & market
    block_e: EvaluationBlock = None   # CV personalisation plan
    block_f: EvaluationBlock = None   # Interview prep (STAR+R)
    block_g: EvaluationBlock = None   # Posting legitimacy

    global_score: float = 0.0        # 1.0 – 5.0
    recommendation: str = ""          # APPLY / SKIP / REVIEW

    # For freelance projects only
    freelance_score: Optional["FreelanceScore"] = None

    # ATS keywords extracted from JD
    ats_keywords: List[str] = field(default_factory=list)

    # Application draft answers (generated when score >= 4.5)
    draft_answers: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_title": self.job_title,
            "company": self.company,
            "url": self.url,
            "evaluated_at": self.evaluated_at,
            "global_score": self.global_score,
            "recommendation": self.recommendation,
            "ats_keywords": self.ats_keywords,
            "blocks": {
                "a": self.block_a.__dict__ if self.block_a else None,
                "b": self.block_b.__dict__ if self.block_b else None,
                "c": self.block_c.__dict__ if self.block_c else None,
                "d": self.block_d.__dict__ if self.block_d else None,
                "e": self.block_e.__dict__ if self.block_e else None,
                "f": self.block_f.__dict__ if self.block_f else None,
                "g": self.block_g.__dict__ if self.block_g else None,
            },
            "freelance_score": self.freelance_score.__dict__ if self.freelance_score else None,
        }


@dataclass
class FreelanceScore:
    """Freelance-specific scoring dimensions."""
    client_reputation: float      # 1-5: reviews, history, completion rate
    budget_realism: float         # 1-5: budget vs. typical market rate
    description_quality: float    # 1-5: clear scope vs. vague ask
    competition_level: float      # 1-5 (inverted: 5=low competition)
    skills_match: float           # 1-5: your skills vs. required
    timeline_feasibility: float   # 1-5: deadline is realistic
    global_score: float = 0.0
    recommendation: str = ""


# ---------------------------------------------------------------------------
# Archetype detection
# ---------------------------------------------------------------------------

ARCHETYPES = {
    "Freelance IT": ["develop", "build", "code", "api", "frontend", "backend", "mobile", "app", "web"],
    "Freelance Design": ["design", "ui", "ux", "figma", "branding", "logo", "graphic"],
    "Freelance Writing": ["write", "content", "blog", "copywriting", "article", "seo"],
    "Freelance Civil": ["structural", "cad", "autocad", "construction", "foundation", "concrete"],
    "AI/ML Engineer": ["llm", "machine learning", "deep learning", "neural", "pytorch", "tensorflow", "nlp"],
    "Agentic/Automation": ["agent", "orchestration", "workflow", "hitl", "multi-agent", "automation"],
    "Solutions Architect": ["architecture", "enterprise", "integration", "design", "systems", "solution"],
    "Product Manager": ["prd", "roadmap", "discovery", "stakeholder", "product manager", "product owner"],
    "Software Engineer": ["engineer", "developer", "programming", "software", "fullstack", "backend", "frontend"],
    "Civil Engineer": ["structural engineer", "civil engineer", "infrastructure", "project manager civil"],
    "Data Engineer": ["data pipeline", "etl", "spark", "airflow", "dbt", "warehouse"],
    "DevOps/Platform": ["devops", "kubernetes", "terraform", "ci/cd", "platform engineer", "sre"],
}


def detect_archetype(description: str) -> str:
    desc = description.lower()
    scores = {}
    for arch, keywords in ARCHETYPES.items():
        scores[arch] = sum(1 for kw in keywords if kw in desc)
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"


# ---------------------------------------------------------------------------
# Posting legitimacy signals
# ---------------------------------------------------------------------------

EXPIRED_SIGNALS = [
    "job no longer available",
    "no longer open",
    "position has been filled",
    "this job has expired",
    "listing has expired",
    "this position is no longer",
    "role has been filled",
    "application period has closed",
]


def check_posting_legitimacy(job: Job, html_content: str = "") -> EvaluationBlock:
    """
    Block G — Posting Legitimacy.
    Uses available signals without requiring Playwright (requests-based fallback).
    """
    signals = []
    tier = "High Confidence"

    # 1. Posting age
    if job.posted_date:
        age_days = (datetime.now() - job.posted_date).days
        if age_days <= 14:
            signals.append({"signal": "Posting age", "finding": f"{age_days} days old", "weight": "Positive"})
        elif age_days <= 45:
            signals.append({"signal": "Posting age", "finding": f"{age_days} days old", "weight": "Neutral"})
        else:
            signals.append({"signal": "Posting age", "finding": f"{age_days} days old (>45d)", "weight": "Concerning"})

    # 2. Expired signals in HTML
    if html_content:
        html_lower = html_content.lower()
        for signal in EXPIRED_SIGNALS:
            if signal in html_lower:
                signals.append({"signal": "Closed indicator", "finding": f'Found: "{signal}"', "weight": "Concerning"})
                tier = "Suspicious"
                break

    # 3. Description quality
    desc = job.description or ""
    word_count = len(desc.split())
    tech_mentions = len(re.findall(r'\b(python|javascript|java|sql|aws|azure|react|node|docker|git)\b', desc.lower()))

    if word_count > 300 and tech_mentions > 2:
        signals.append({"signal": "Description quality", "finding": f"{word_count} words, {tech_mentions} tech mentions", "weight": "Positive"})
    elif word_count < 100:
        signals.append({"signal": "Description quality", "finding": "Very short/vague description", "weight": "Concerning"})
        if tier == "High Confidence":
            tier = "Proceed with Caution"

    # 4. Salary transparency
    if job.salary and (job.salary.min_amount or job.salary.max_amount):
        signals.append({"signal": "Salary transparency", "finding": str(job.salary), "weight": "Positive"})
    else:
        signals.append({"signal": "Salary transparency", "finding": "Not disclosed", "weight": "Neutral"})

    # 5. URL still valid (basic check)
    if job.url and ("error" in job.url.lower() or "expired" in job.url.lower()):
        signals.append({"signal": "URL status", "finding": "URL contains error/expired indicator", "weight": "Concerning"})
        tier = "Suspicious"

    # Score map
    score_map = {"High Confidence": 4.5, "Proceed with Caution": 3.0, "Suspicious": 1.5}
    score = score_map.get(tier, 3.0)

    return EvaluationBlock(
        name="Posting Legitimacy",
        score=score,
        summary=f"{tier} — {len(signals)} signals analyzed",
        details={"tier": tier, "signals": signals},
    )


# ---------------------------------------------------------------------------
# Core evaluator
# ---------------------------------------------------------------------------

class JobEvaluator:
    """
    Evaluates jobs and freelance projects on the career-ops A-F+G scoring system.

    Requires a user profile (for CV match) and optionally an OpenAI client
    for AI-powered blocks. Falls back to heuristic scoring if no API key.
    """

    def __init__(self, user_profile: UserProfile, openai_api_key: str = None,
                 model: str = "gpt-4o-mini",
                 progress_callback: Callable[[str], None] = None):
        self.profile = user_profile
        self.model = model
        self.progress_cb = progress_callback or (lambda msg: None)
        self._client = None

        if openai_api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=openai_api_key, timeout=45, max_retries=1)
            except ImportError:
                log.warning("openai package not installed — using heuristic scoring")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def evaluate(self, job: Job, html_content: str = "") -> JobEvaluationResult:
        """Run full A-G evaluation on a job or freelance project."""
        self.progress_cb("Detecting archetype...")
        archetype = detect_archetype(job.description or "")
        is_freelance = job.job_type == JobType.FREELANCE

        self.progress_cb("Block A: Role summary...")
        block_a = self._block_a(job, archetype)

        self.progress_cb("Block B: CV match...")
        block_b = self._block_b(job)

        self.progress_cb("Block C: Level & strategy...")
        block_c = self._block_c(job, archetype)

        self.progress_cb("Block D: Compensation...")
        block_d = self._block_d(job)

        self.progress_cb("Block E: CV personalisation plan...")
        block_e = self._block_e(job, block_b)

        self.progress_cb("Block F: Interview prep...")
        block_f = self._block_f(job, archetype)

        self.progress_cb("Block G: Posting legitimacy...")
        block_g = check_posting_legitimacy(job, html_content)

        self.progress_cb("Calculating global score...")
        # Weighted average: B (35%), D (20%), G (20%), A (10%), C (5%), E (5%), F (5%)
        global_score = (
            block_b.score * 0.35 +
            block_d.score * 0.20 +
            block_g.score * 0.20 +
            block_a.score * 0.10 +
            block_c.score * 0.05 +
            block_e.score * 0.05 +
            block_f.score * 0.05
        )
        global_score = round(min(5.0, max(1.0, global_score)), 1)

        if global_score >= 4.5:
            recommendation = "APPLY — Strong match"
        elif global_score >= 4.0:
            recommendation = "APPLY — Good match"
        elif global_score >= 3.5:
            recommendation = "REVIEW — Decent but not ideal"
        else:
            recommendation = "SKIP — Below threshold"

        # ATS keywords
        ats_keywords = self._extract_ats_keywords(job.description or "")

        # Freelance scoring
        freelance_score = None
        if is_freelance:
            self.progress_cb("Freelance project scoring...")
            freelance_score = self._score_freelance(job)

        return JobEvaluationResult(
            job_title=job.title,
            company=job.company.name if job.company else "",
            url=job.url,
            evaluated_at=datetime.now().isoformat(),
            block_a=block_a,
            block_b=block_b,
            block_c=block_c,
            block_d=block_d,
            block_e=block_e,
            block_f=block_f,
            block_g=block_g,
            global_score=global_score,
            recommendation=recommendation,
            ats_keywords=ats_keywords,
            freelance_score=freelance_score,
        )

    # ------------------------------------------------------------------
    # Block implementations
    # ------------------------------------------------------------------

    def _block_a(self, job: Job, archetype: str) -> EvaluationBlock:
        """Block A — Role Summary."""
        location = str(job.location) if job.location else "Not specified"
        remote = "Remote" if (job.location and job.location.is_remote) else ("Hybrid" if (job.location and job.location.is_hybrid) else "On-site")
        salary_str = str(job.salary) if job.salary else "Not disclosed"

        summary = f"{archetype} | {remote} | {salary_str}"
        details = {
            "archetype": archetype,
            "location": location,
            "remote_policy": remote,
            "employment_type": job.employment_type,
            "salary": salary_str,
            "source": job.source,
        }
        # Score based on archetype match with user preferences
        score = 4.0
        if hasattr(self.profile, 'preferred_job_types'):
            from core.database.models import JobType
            if job.job_type in self.profile.preferred_job_types:
                score = 4.5
        return EvaluationBlock(name="Role Summary", score=score, summary=summary, details=details)

    def _block_b(self, job: Job) -> EvaluationBlock:
        """Block B — CV Match (skills, experience, requirements)."""
        user_skills = {s.lower() for s in (self.profile.skills or [])}
        req = job.requirements

        required_skills = [s.lower() for s in (req.skills_required if req else [])]
        preferred_skills = [s.lower() for s in (req.skills_preferred if req else [])]

        matched_required = [s for s in required_skills if s in user_skills]
        matched_preferred = [s for s in preferred_skills if s in user_skills]
        missing_required = [s for s in required_skills if s not in user_skills]

        if required_skills:
            pct = len(matched_required) / len(required_skills) * 100
        else:
            # Try keyword match against description
            desc_words = set(re.findall(r'\b\w+\b', (job.description or "").lower()))
            overlap = len(user_skills & desc_words)
            pct = min(80.0, overlap * 10)

        # Experience check
        exp_ok = True
        if req and req.experience_years and hasattr(self.profile, 'experience_years'):
            if self.profile.experience_years < req.experience_years * 0.75:
                exp_ok = False

        # Score: 1-5
        if pct >= 80 and exp_ok:
            score = 4.5
        elif pct >= 60 and exp_ok:
            score = 3.5
        elif pct >= 40:
            score = 2.5
        else:
            score = 1.5

        mitigation = []
        for skill in missing_required[:3]:
            mitigation.append(f"Gap: '{skill}' — highlight adjacent experience or transferable skill")

        summary = f"{pct:.0f}% skills match | {len(matched_required)}/{len(required_skills)} required | {len(missing_required)} gaps"
        details = {
            "matched_required": matched_required,
            "matched_preferred": matched_preferred,
            "missing_required": missing_required,
            "skill_match_pct": round(pct, 1),
            "experience_ok": exp_ok,
            "gap_mitigation": mitigation,
        }
        return EvaluationBlock(name="CV Match", score=score, summary=summary, details=details)

    def _block_c(self, job: Job, archetype: str) -> EvaluationBlock:
        """Block C — Level & Strategy."""
        req = job.requirements
        required_exp = req.experience_years if req else None
        user_exp = getattr(self.profile, 'experience_years', 0)

        if required_exp is None:
            # Infer from title
            title_lower = job.title.lower()
            if any(w in title_lower for w in ["senior", "lead", "staff", "principal"]):
                required_exp = 5
            elif any(w in title_lower for w in ["junior", "associate", "entry"]):
                required_exp = 1
            else:
                required_exp = 3

        if user_exp >= required_exp:
            level_match = "Match or overqualified"
            score = 4.0
        elif user_exp >= required_exp * 0.75:
            level_match = "Slightly under — addressable"
            score = 3.5
        else:
            level_match = "Significant gap — stretch role"
            score = 2.0

        strategy = []
        if user_exp < required_exp:
            strategy.append("Lead with impact over tenure (outcomes, not years)")
            strategy.append("Emphasise ownership and autonomy in past roles")
        if "senior" in job.title.lower() and user_exp >= required_exp:
            strategy.append("Position as ready for staff-level scope")

        summary = f"{level_match} (you: {user_exp}y, required: {required_exp}y)"
        details = {"level_match": level_match, "required_exp": required_exp, "user_exp": user_exp, "strategy": strategy}
        return EvaluationBlock(name="Level & Strategy", score=score, summary=summary, details=details)

    def _block_d(self, job: Job) -> EvaluationBlock:
        """Block D — Compensation & Market."""
        if not job.salary:
            return EvaluationBlock(
                name="Compensation",
                score=3.0,
                summary="Salary not disclosed — market data unavailable",
                details={"disclosed": False},
            )

        salary = job.salary
        mid = None
        if salary.min_amount and salary.max_amount:
            mid = (salary.min_amount + salary.max_amount) / 2
        elif salary.min_amount:
            mid = salary.min_amount * 1.15
        elif salary.max_amount:
            mid = salary.max_amount

        # Rough market benchmarks by job type (USD/year)
        market_ranges = {
            JobType.IT_PROGRAMMING: (80000, 180000),
            JobType.CIVIL_ENGINEERING: (60000, 120000),
            JobType.DIGITAL_MARKETING: (50000, 100000),
            JobType.FREELANCE: (40, 200),  # hourly
            JobType.OTHER: (50000, 100000),
        }
        low, high = market_ranges.get(job.job_type, (50000, 100000))
        market_mid = (low + high) / 2

        period = salary.period.lower()
        compare_mid = mid

        # Normalise to annual for comparison (rough)
        if "hour" in period and mid:
            compare_mid = mid * 2000
        elif "month" in period and mid:
            compare_mid = mid * 12

        if compare_mid and compare_mid >= market_mid * 1.15:
            score = 5.0
            comp_status = "Top quartile"
        elif compare_mid and compare_mid >= market_mid * 0.9:
            score = 4.0
            comp_status = "Competitive"
        elif compare_mid and compare_mid >= market_mid * 0.75:
            score = 3.0
            comp_status = "Below market"
        else:
            score = 2.0
            comp_status = "Well below market"

        summary = f"{comp_status} — {salary} (market mid ~{market_mid:,.0f})"
        details = {
            "disclosed": True,
            "salary_str": str(salary),
            "mid_point": mid,
            "market_mid": market_mid,
            "comp_status": comp_status,
        }
        return EvaluationBlock(name="Compensation", score=score, summary=summary, details=details)

    def _block_e(self, job: Job, block_b: EvaluationBlock) -> EvaluationBlock:
        """Block E — CV Personalisation Plan."""
        changes = []
        desc = job.description or ""
        title = job.title.lower()

        # Extract top keywords from JD
        keywords = self._extract_ats_keywords(desc)[:10]

        # Summary rewrite suggestion
        user_title = getattr(self.profile, 'current_title', 'Professional')
        changes.append({
            "section": "Summary",
            "action": f"Lead with '{job.title}' framing, mention {keywords[:3]}",
        })

        # Skills section
        missing = block_b.details.get("missing_required", [])
        if missing:
            changes.append({
                "section": "Skills",
                "action": f"Add adjacent skills for gaps: {', '.join(missing[:3])}",
            })

        # Experience bullets
        changes.append({
            "section": "Experience",
            "action": f"Reorder bullets to lead with {keywords[0] if keywords else 'most relevant'} experience",
        })

        # ATS keywords injection
        changes.append({
            "section": "ATS",
            "action": f"Include verbatim: {', '.join(keywords[:5])}",
        })

        score = min(5.0, 3.0 + len(changes) * 0.3)
        summary = f"{len(changes)} CV changes recommended"
        details = {"changes": changes, "top_keywords": keywords}
        return EvaluationBlock(name="CV Personalisation", score=score, summary=summary, details=details)

    def _block_f(self, job: Job, archetype: str) -> EvaluationBlock:
        """Block F — Interview Prep (STAR+R story starters)."""
        desc = (job.description or "").lower()
        stories = []

        # Generic STAR+R templates by archetype
        story_map = {
            "AI/ML Engineer": [
                "Situation: production ML model degraded. Task: reduce latency by 30%. Action: profiled, rewrote inference pipeline. Result: 42% improvement. Reflection: monitor before shipping.",
                "Situation: stakeholder wanted 'more AI'. Task: scope a real business problem. Action: ran discovery workshops. Result: ROI-positive use case shipped in 6 weeks.",
            ],
            "Software Engineer": [
                "Situation: legacy monolith blocking releases. Task: extract auth service. Action: strangler fig pattern, feature-flagged rollout. Result: deploy frequency 2x. Reflection: incremental > big bang.",
                "Situation: p95 latency spiking. Task: diagnose under load. Action: profiled DB queries, added read replicas. Result: latency -60%.",
            ],
            "Civil Engineer": [
                "Situation: design review found foundation spec underperformed. Task: redesign within budget. Action: revised soil report, optimised footing. Result: cost saved $40K, schedule kept.",
            ],
            "Solutions Architect": [
                "Situation: client needed multi-cloud redundancy. Task: architect HA system. Action: designed active-active with auto-failover. Result: 99.99% uptime SLA met.",
            ],
        }

        # Pick relevant stories
        arch_key = next((k for k in story_map if k in archetype), None)
        if arch_key:
            stories = story_map[arch_key]
        else:
            stories = [
                "Describe a technical challenge you solved autonomously.",
                "Tell me about a time you disagreed with a decision and how you handled it.",
                "Give an example of a project you shipped under a tight deadline.",
            ]

        score = 4.0
        summary = f"{len(stories)} STAR+R stories prepared for {archetype}"
        details = {"archetype": archetype, "stories": stories}
        return EvaluationBlock(name="Interview Prep", score=score, summary=summary, details=details)

    # ------------------------------------------------------------------
    # Freelance scoring
    # ------------------------------------------------------------------

    def _score_freelance(self, job: Job) -> FreelanceScore:
        """Score a freelance project on 6 dimensions."""
        desc = (job.description or "").lower()
        salary = job.salary

        # 1. Client reputation (use extra_data if available)
        client_rating = job.extra_data.get("client_rating", 0)
        client_jobs_posted = job.extra_data.get("client_jobs_posted", 0)
        if client_rating >= 4.5 and client_jobs_posted >= 5:
            rep_score = 5.0
        elif client_rating >= 4.0:
            rep_score = 4.0
        elif client_rating >= 3.0:
            rep_score = 3.0
        elif client_rating > 0:
            rep_score = 2.0
        else:
            rep_score = 3.0  # Unknown — neutral

        # 2. Budget realism
        budget_score = 3.0
        if salary and salary.min_amount:
            # Rough: $500+ fixed or $25+/hr is realistic for basic work
            if salary.period == "hour" and salary.min_amount >= 50:
                budget_score = 5.0
            elif salary.period == "hour" and salary.min_amount >= 25:
                budget_score = 4.0
            elif salary.period == "hour":
                budget_score = 2.0
            elif salary.min_amount >= 1000:
                budget_score = 4.0
            elif salary.min_amount >= 300:
                budget_score = 3.0
            else:
                budget_score = 2.0

        # 3. Description quality
        word_count = len(desc.split())
        has_deliverables = any(w in desc for w in ["deliverable", "milestone", "requirement", "specification", "output"])
        if word_count > 200 and has_deliverables:
            desc_score = 5.0
        elif word_count > 100:
            desc_score = 4.0
        elif word_count > 50:
            desc_score = 3.0
        else:
            desc_score = 1.5  # Too vague

        # 4. Competition level (lower proposals = higher score)
        proposals = job.extra_data.get("proposals_count", -1)
        if proposals == -1:
            comp_score = 3.0
        elif proposals <= 5:
            comp_score = 5.0
        elif proposals <= 15:
            comp_score = 4.0
        elif proposals <= 30:
            comp_score = 3.0
        else:
            comp_score = 2.0

        # 5. Skills match
        user_skills = {s.lower() for s in (self.profile.skills or [])}
        req = job.requirements
        required = [s.lower() for s in (req.skills_required if req else [])]
        if required:
            matched = sum(1 for s in required if s in user_skills)
            skills_score = min(5.0, 1.0 + (matched / len(required)) * 4)
        else:
            desc_words = set(re.findall(r'\b\w+\b', desc))
            overlap = len(user_skills & desc_words)
            skills_score = min(5.0, 2.0 + overlap * 0.5)

        # 6. Timeline feasibility
        deadline_mentioned = any(w in desc for w in ["urgent", "asap", "immediately", "rush", "today"])
        if deadline_mentioned:
            timeline_score = 2.5
        else:
            timeline_score = 4.0

        scores = [rep_score, budget_score, desc_score, comp_score, skills_score, timeline_score]
        global_score = round(sum(scores) / len(scores), 1)

        if global_score >= 4.0:
            rec = "BID — Strong project"
        elif global_score >= 3.0:
            rec = "BID — Worth a proposal"
        else:
            rec = "SKIP — Low value/quality"

        return FreelanceScore(
            client_reputation=rep_score,
            budget_realism=budget_score,
            description_quality=desc_score,
            competition_level=comp_score,
            skills_match=skills_score,
            timeline_feasibility=timeline_score,
            global_score=global_score,
            recommendation=rec,
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def _extract_ats_keywords(self, text: str) -> List[str]:
        """Extract high-value ATS keywords from JD."""
        # Remove common stop words
        stop = {"the", "and", "or", "in", "of", "to", "a", "an", "is", "are",
                "for", "with", "on", "at", "by", "from", "as", "we", "you",
                "will", "be", "have", "this", "that", "it", "our", "your",
                "not", "but", "if", "can", "may", "must", "should", "would"}

        words = re.findall(r'\b[A-Za-z][A-Za-z0-9+#\-\.]{2,}\b', text)
        freq: Dict[str, int] = {}
        for w in words:
            lower = w.lower()
            if lower not in stop and len(lower) > 3:
                freq[lower] = freq.get(lower, 0) + 1

        # Sort by frequency and return top 20
        sorted_kw = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, _ in sorted_kw[:20]]

    def _ai_call(self, prompt: str, temperature: float = 0.3) -> Optional[str]:
        """Optional AI call via OpenAI (falls back to None if unavailable)."""
        if not self._client:
            return None
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert job search assistant."},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=800,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            log.warning(f"AI call failed: {e}")
            return None


# ---------------------------------------------------------------------------
# Batch evaluation helpers
# ---------------------------------------------------------------------------

def batch_evaluate(jobs: List[Job], user_profile: UserProfile,
                   openai_api_key: str = None,
                   progress_callback: Callable[[int, int, str], None] = None) -> List[JobEvaluationResult]:
    """Evaluate a list of jobs, calling progress_callback(idx, total, title) each step."""
    evaluator = JobEvaluator(user_profile, openai_api_key)
    results = []
    for i, job in enumerate(jobs):
        if progress_callback:
            progress_callback(i + 1, len(jobs), job.title)
        try:
            result = evaluator.evaluate(job)
            results.append(result)
        except Exception as e:
            log.error(f"Failed to evaluate {job.title}: {e}")
    return results


def score_label(score: float) -> str:
    """Human-readable score label."""
    if score >= 4.5:
        return "Strong match"
    elif score >= 4.0:
        return "Good match"
    elif score >= 3.5:
        return "Decent"
    elif score >= 3.0:
        return "Marginal"
    else:
        return "Skip"
