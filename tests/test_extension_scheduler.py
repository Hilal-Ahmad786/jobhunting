"""Runs the real extension service worker against a stubbed `chrome` (Node) and checks the safety rules."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core.ingest.autosearch_plan import AutoSearchPlan

NODE = shutil.which("node")
HARNESS = Path(__file__).parent / "js" / "run_background.js"
pytestmark = pytest.mark.skipif(not NODE, reason="Node.js not installed")


def run(tmp_path, plan: dict, scenario: str) -> dict:
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan))
    out = subprocess.run([NODE, str(HARNESS), str(plan_file), scenario], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    report = json.loads(out.stdout.strip().splitlines()[-1])
    assert "crash" not in report, report.get("crash")
    return report


def make_plan(**kw) -> dict:
    p = AutoSearchPlan(enabled=True, keywords=["Civil Engineer", "Site Engineer", "Planning Engineer"], places=["Istanbul"])
    p.sites = {"kariyer": {"enabled": True, "max_loads_per_day": kw.get("cap", 12)},
               "linkedin": {"enabled": False}, "upwork": {"enabled": False}}
    return p.for_extension()


def test_plan_contract_matches_what_the_extension_reads(tmp_path):
    plan = make_plan()
    assert set(plan) >= {"enabled", "times", "caps", "visits", "gap_seconds"}
    assert all({"site", "name", "keyword", "url", "domains"} <= set(v) for v in plan["visits"])
    assert plan["caps"] == {"kariyer": 12}


def test_normal_run_sends_jobs_marked_auto(tmp_path):
    report = run(tmp_path, make_plan(), "normal")
    assert report["first"]["loads"] == 3 and report["posts"] == 3
    assert report["post"]["auto"] is True and report["post"]["site"] == "Kariyer.net"
    assert report["counts"]["kariyer"]["loads"] == 3


def test_daily_cap_stops_further_page_loads(tmp_path):
    report = run(tmp_path, make_plan(cap=2), "normal")
    assert report["first"]["loads"] == 2 and len(report["opened"]) == 2


def test_captcha_stops_the_site_for_a_day(tmp_path):
    report = run(tmp_path, make_plan(), "captcha")
    assert report["first"]["loads"] == 1 and report["posts"] == 0          # stopped at the first challenge
    assert "blocked" in report["events"] and report["blocked"] == ["kariyer"]
    assert report["second"]["loads"] == 0 and len(report["opened"]) == 1   # next run doesn't touch the site


def test_alarm_does_nothing_when_auto_search_is_off(tmp_path):
    plan = make_plan()
    plan["enabled"] = False
    report = run(tmp_path, plan, "alarm")
    assert report["opened"] == [] and report["posts"] == 0


def test_alarm_runs_when_on(tmp_path):
    report = run(tmp_path, make_plan(), "alarm")
    assert len(report["opened"]) == 3 and report["posts"] == 3 and report["events"][0] == "run_started"
