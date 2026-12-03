#!/usr/bin/env python3
"""
Interview Prep Generator — STAR+R story bank and company-specific intel.

Adapted from career-ops interview-prep mode.
Generates STAR+R (Situation, Task, Action, Result, Reflection) stories
mapped to job requirements, and builds a persistent story bank.

STAR+R: The Reflection column captures what was learned or what would be done
differently — this signals seniority (juniors describe what happened,
seniors extract lessons).
"""

import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

log = logging.getLogger(__name__)

DB_PATH = Path("data/interview_prep.db")


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class StarStory:
    """A STAR+R story for interview prep."""
    requirement: str    # JD requirement this story addresses
    situation: str
    task: str
    action: str
    result: str
    reflection: str     # What you learned / would do differently
    archetype: str = ""
    company: str = ""
    role: str = ""
    id: Optional[int] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def format(self) -> str:
        return (
            f"**Requirement:** {self.requirement}\n\n"
            f"**S** (Situation): {self.situation}\n"
            f"**T** (Task): {self.task}\n"
            f"**A** (Action): {self.action}\n"
            f"**R** (Result): {self.result}\n"
            f"**R** (Reflection): {self.reflection}"
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "requirement": self.requirement,
            "situation": self.situation,
            "task": self.task,
            "action": self.action,
            "result": self.result,
            "reflection": self.reflection,
            "archetype": self.archetype,
            "company": self.company,
            "role": self.role,
            "created_at": self.created_at,
        }


@dataclass
class CompanyIntel:
    """Company-specific interview intelligence."""
    company: str
    role: str
    culture_notes: str = ""
    interview_format: str = ""
    known_questions: List[str] = field(default_factory=list)
    red_flags: List[str] = field(default_factory=list)
    prep_tips: List[str] = field(default_factory=list)
    glassdoor_rating: Optional[float] = None


# ---------------------------------------------------------------------------
# Story templates by archetype
# ---------------------------------------------------------------------------

STORY_TEMPLATES: Dict[str, List[Dict[str, str]]] = {
    "Software Engineer": [
        {
            "requirement": "Performance optimization",
            "situation": "Our API p95 latency was 2.1s under moderate load, causing user drop-off.",
            "task": "Reduce latency to under 500ms without infrastructure cost increase.",
            "action": "Profiled with py-spy, identified N+1 queries in ORM, added Redis caching layer, added DB indexes.",
            "result": "p95 latency dropped to 380ms (82% improvement). Zero extra infra cost.",
            "reflection": "I now profile before optimizing — my first instinct was to add caching everywhere, but profiling showed the bottleneck was actually the ORM.",
        },
        {
            "requirement": "Legacy codebase modernization",
            "situation": "Monolithic codebase blocked our team from deploying independently.",
            "task": "Extract the auth service without breaking the monolith.",
            "action": "Strangler fig pattern: duplicated auth logic, feature-flagged new service, migrated traffic 10% at a time over 6 weeks.",
            "result": "Deploy frequency went from biweekly to daily. Team velocity +40%.",
            "reflection": "Incremental beats big-bang every time. The strangler fig required more planning but zero downtime vs. the risky cutover we'd originally planned.",
        },
        {
            "requirement": "Cross-team collaboration",
            "situation": "Frontend and backend teams kept shipping breaking API changes.",
            "task": "Establish a contract that prevented regressions.",
            "action": "Introduced OpenAPI contract testing via Pact, added to CI pipeline, ran a 2h workshop for both teams.",
            "result": "API breaking changes dropped to 0 in 3 months. Both teams adopted it voluntarily for new endpoints.",
            "reflection": "The workshop was what made it stick — tooling alone doesn't change culture, but tooling + shared understanding does.",
        },
    ],
    "AI/ML Engineer": [
        {
            "requirement": "Production ML deployment",
            "situation": "Our recommendation model worked in notebooks but failed in prod due to feature drift.",
            "task": "Make the model reliable in production with monitoring.",
            "action": "Built a feature pipeline with Great Expectations validation, added Evidently drift monitoring, set up auto-rollback when PSI > 0.2.",
            "result": "Model uptime 99.8% over 6 months. Caught 3 silent failures before they affected users.",
            "reflection": "Most ML problems in production are data problems, not model problems. I now design monitoring before I design the model.",
        },
        {
            "requirement": "LLM evaluation and reliability",
            "situation": "Our LLM-powered feature had inconsistent outputs — some users loved it, others hated it.",
            "task": "Build a systematic eval framework to catch regressions.",
            "action": "Created 500-item eval set with human labels, built automated eval pipeline with GPT-4 as judge, set score thresholds per prompt type.",
            "result": "Caught 2 prompt regressions before shipping. Mean eval score improved from 3.1 to 4.2/5 over 3 sprints.",
            "reflection": "Vibes-based evaluation doesn't scale. The investment in a proper eval set paid back in the first sprint when we caught a regression I would have missed.",
        },
    ],
    "Civil Engineer": [
        {
            "requirement": "Structural design under constraints",
            "situation": "Client needed a structural redesign after soil report showed weaker bearing capacity than assumed.",
            "task": "Redesign foundation within existing budget and 2-week timeline.",
            "action": "Ran parametric analysis in ETABS, consulted geotech, proposed mat foundation upgrade — cheaper than piles.",
            "result": "Saved client $40K, met timeline, passed inspection first attempt.",
            "reflection": "The conservative initial assumption cost time, but the redesign taught me to always build contingency for geotech surprises into project schedules.",
        },
    ],
    "Freelance IT": [
        {
            "requirement": "Delivering under client pressure",
            "situation": "Client changed scope 3 days before delivery — wanted mobile-responsive version of a desktop-only app.",
            "task": "Deliver responsive design within existing timeline and budget.",
            "action": "Used CSS Grid + media queries, prioritized critical screens, communicated which screens were out of scope in writing.",
            "result": "Delivered 80% of screens on time, remaining 20% in 48h post-launch. Client left 5-star review.",
            "reflection": "Document scope changes in writing immediately. I now use a simple change log shared with the client — it prevented disputes.",
        },
    ],
    "Solutions Architect": [
        {
            "requirement": "Multi-cloud architecture design",
            "situation": "Client needed HA system with RTO < 1h and RPO < 15min across two cloud providers.",
            "task": "Design active-active architecture without doubling infrastructure cost.",
            "action": "Designed active-active with global load balancer, async replication, automated failover. Used spot instances for non-critical workloads to offset cost.",
            "result": "Met SLA in 3 dr-tests. Cost 35% above single-cloud (vs expected 80% premium).",
            "reflection": "Active-active sounds complex but the runbook is simpler than active-passive because failover is automatic — I'd default to this for RTO < 2h requirements.",
        },
    ],
    "General": [
        {
            "requirement": "Dealing with ambiguity",
            "situation": "Inherited a project with no documentation and the original engineer had left.",
            "task": "Understand the system well enough to ship a critical feature in 3 weeks.",
            "action": "Traced the call graph, wrote ADRs for every decision I uncovered, paired with the QA team to map edge cases.",
            "result": "Shipped the feature on time with 0 regressions. The ADRs became the project's first real documentation.",
            "reflection": "Ambiguity is information debt. Investing 3 days in documentation upfront saved more than that in debugging later.",
        },
        {
            "requirement": "Disagreeing with a decision",
            "situation": "Tech lead proposed a framework I believed would slow us down significantly.",
            "task": "Make my case without derailing the team decision.",
            "action": "Built a 2-page comparison doc with benchmarks, scheduled a 30-min review, proposed a 1-week spike to test both options.",
            "result": "Team ran the spike, chose a hybrid approach. We kept the parts of the framework that made sense, dropped the rest.",
            "reflection": "Coming with data and a low-cost trial proposal is more persuasive than opinion. I use this pattern whenever I want to challenge a direction.",
        },
    ],
}


# ---------------------------------------------------------------------------
# Interview prep generator
# ---------------------------------------------------------------------------

class InterviewPrepGenerator:
    """
    Generates STAR+R stories, maintains a story bank, and produces
    company-specific interview intelligence reports.
    """

    def __init__(self, db_path: Path = None, openai_api_key: str = None,
                 model: str = "gpt-4o-mini"):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._client = None
        if openai_api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=openai_api_key, timeout=45, max_retries=1)
            except ImportError:
                pass

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS stories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    requirement TEXT NOT NULL,
                    situation TEXT NOT NULL,
                    task TEXT NOT NULL,
                    action TEXT NOT NULL,
                    result TEXT NOT NULL,
                    reflection TEXT NOT NULL,
                    archetype TEXT DEFAULT '',
                    company TEXT DEFAULT '',
                    role TEXT DEFAULT '',
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS company_intel (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    intel_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(company, role)
                )
            """)

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    # ------------------------------------------------------------------
    # Story bank
    # ------------------------------------------------------------------

    def get_stories_for_job(self, job, user_profile=None) -> List[StarStory]:
        """
        Return relevant STAR+R stories for a given job.
        First checks the saved story bank, then falls back to templates.
        """
        from core.ai.job_evaluator import detect_archetype
        archetype = detect_archetype(job.description or "")

        # Check saved stories first
        saved = self._load_stories(archetype=archetype, company=job.company.name if job.company else "")
        if saved:
            return saved

        # Fall back to built-in templates
        templates = STORY_TEMPLATES.get(archetype) or STORY_TEMPLATES.get("General", [])
        stories = []
        for t in templates:
            stories.append(StarStory(
                requirement=t["requirement"],
                situation=t["situation"],
                task=t["task"],
                action=t["action"],
                result=t["result"],
                reflection=t["reflection"],
                archetype=archetype,
                company=job.company.name if job.company else "",
                role=job.title,
            ))
        return stories

    def save_story(self, story: StarStory) -> int:
        """Save a STAR+R story to the bank. Returns new ID."""
        with self._conn() as conn:
            cursor = conn.execute(
                """INSERT INTO stories
                   (requirement, situation, task, action, result, reflection,
                    archetype, company, role, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (story.requirement, story.situation, story.task, story.action,
                 story.result, story.reflection, story.archetype,
                 story.company, story.role, datetime.now().isoformat())
            )
            story.id = cursor.lastrowid
        return story.id

    def _load_stories(self, archetype: str = None, company: str = None) -> List[StarStory]:
        query = "SELECT * FROM stories WHERE 1=1"
        params = []
        if archetype:
            query += " AND archetype=?"
            params.append(archetype)
        if company:
            query += " AND company=?"
            params.append(company)
        query += " ORDER BY created_at DESC"

        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()

        return [StarStory(
            id=r["id"],
            requirement=r["requirement"],
            situation=r["situation"],
            task=r["task"],
            action=r["action"],
            result=r["result"],
            reflection=r["reflection"],
            archetype=r["archetype"],
            company=r["company"],
            role=r["role"],
            created_at=r["created_at"],
        ) for r in rows]

    def get_all_stories(self) -> List[StarStory]:
        return self._load_stories()

    # ------------------------------------------------------------------
    # Company intelligence
    # ------------------------------------------------------------------

    def generate_company_intel(self, company: str, role: str, job_description: str = "") -> CompanyIntel:
        """Generate company-specific interview intelligence."""
        # Check cache first
        cached = self._load_intel(company, role)
        if cached:
            return cached

        intel = CompanyIntel(company=company, role=role)

        # Basic heuristics from job description
        if job_description:
            desc_lower = job_description.lower()

            # Interview format signals
            if "take-home" in desc_lower or "coding challenge" in desc_lower:
                intel.interview_format = "Likely includes take-home coding challenge"
            elif "technical screen" in desc_lower:
                intel.interview_format = "Technical screening call + interviews"
            else:
                intel.interview_format = "Standard technical interviews (verify on Glassdoor)"

            # Culture signals
            culture_words = []
            culture_map = {
                "fast-paced": "high velocity, expect context-switching",
                "startup": "early-stage pace, wear many hats",
                "collaborative": "team-oriented, communication is valued",
                "ownership": "high individual autonomy expected",
                "data-driven": "expect to back opinions with data",
            }
            for word, meaning in culture_map.items():
                if word in desc_lower:
                    culture_words.append(meaning)
            intel.culture_notes = "; ".join(culture_words) if culture_words else "Culture not inferred — check Glassdoor"

        # Standard prep tips
        intel.prep_tips = [
            f"Research {company}'s recent product announcements (last 3 months)",
            "Prepare 2-3 questions about the team's current biggest challenge",
            "Have metrics ready for your top 2-3 achievements",
            "Know your 'why {company}' answer — specificity beats enthusiasm",
        ]

        # Common red-flag questions to prepare for
        intel.known_questions = [
            "Why are you leaving your current role?",
            "Tell me about a time you failed and what you learned.",
            "How do you handle disagreement with your manager?",
            "Where do you see yourself in 3 years?",
            f"Why {company} specifically?",
        ]

        # If AI available, enhance with real research
        if self._client:
            intel = self._enhance_with_ai(intel, job_description)

        self._save_intel(intel)
        return intel

    def _enhance_with_ai(self, intel: CompanyIntel, job_desc: str) -> CompanyIntel:
        """Use AI to enhance company intel with real research."""
        try:
            prompt = f"""Research {intel.company} for a {intel.role} interview.
            Job description excerpt: {job_desc[:1000]}

            Provide JSON with:
            - culture_notes: 2-3 sentences about company culture
            - interview_format: typical interview process
            - known_questions: 5 likely interview questions
            - prep_tips: 5 specific prep tips
            - red_flags: 2-3 potential red flags to watch for

            Return only valid JSON."""

            resp = self._client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3, max_tokens=600,
            )
            data = json.loads(resp.choices[0].message.content.strip())
            intel.culture_notes = data.get("culture_notes", intel.culture_notes)
            intel.interview_format = data.get("interview_format", intel.interview_format)
            intel.known_questions = data.get("known_questions", intel.known_questions)
            intel.prep_tips = data.get("prep_tips", intel.prep_tips)
            intel.red_flags = data.get("red_flags", [])
        except Exception as e:
            log.warning(f"AI intel enhancement failed: {e}")
        return intel

    def _save_intel(self, intel: CompanyIntel):
        with self._conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO company_intel
                   (company, role, intel_json, created_at)
                   VALUES (?, ?, ?, ?)""",
                (intel.company, intel.role,
                 json.dumps(intel.__dict__), datetime.now().isoformat())
            )

    def _load_intel(self, company: str, role: str) -> Optional[CompanyIntel]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT intel_json FROM company_intel WHERE company=? AND role=?",
                (company, role)
            ).fetchone()
        if not row:
            return None
        data = json.loads(row["intel_json"])
        intel = CompanyIntel(company=data["company"], role=data["role"])
        intel.__dict__.update(data)
        return intel

    # ------------------------------------------------------------------
    # Report generation
    # ------------------------------------------------------------------

    def generate_prep_report(self, job, user_profile=None) -> str:
        """Generate a complete interview prep report for a job."""
        company = job.company.name if job.company else "Company"
        role = job.title
        stories = self.get_stories_for_job(job, user_profile)
        intel = self.generate_company_intel(company, role, job.description or "")

        lines = [
            f"# Interview Prep — {company}: {role}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d')}",
            "",
            "---",
            "",
            "## Company Intelligence",
            "",
            f"**Culture:** {intel.culture_notes}",
            f"**Interview Format:** {intel.interview_format}",
            "",
        ]

        if intel.prep_tips:
            lines += ["### Prep Tips", ""]
            for tip in intel.prep_tips:
                lines.append(f"- {tip}")
            lines.append("")

        if intel.red_flags:
            lines += ["### Red Flags to Watch", ""]
            for flag in intel.red_flags:
                lines.append(f"- {flag}")
            lines.append("")

        lines += [
            "---",
            "",
            "## STAR+R Story Bank",
            f"({len(stories)} stories prepared)",
            "",
        ]

        for i, story in enumerate(stories, 1):
            lines += [
                f"### Story {i}: {story.requirement}",
                "",
                story.format(),
                "",
            ]

        if intel.known_questions:
            lines += [
                "---",
                "",
                "## Likely Questions",
                "",
            ]
            for q in intel.known_questions:
                lines.append(f"- {q}")

        return "\n".join(lines)
