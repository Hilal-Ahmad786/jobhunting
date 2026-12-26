from datetime import datetime
from core.utils import daily_automation as d


def test_due_logic():
    assert not d.hunt_due(datetime(2026, 12, 27, 8, 0), {})
    assert d.hunt_due(datetime(2026, 12, 27, 8, 45), {})
    assert not d.hunt_due(datetime(2026, 12, 27, 9, 0), {"hunt_day": "2026-12-27"})
    assert d.replies_due(10_000, {"replies_ts": 0}) and not d.replies_due(10_000, {"replies_ts": 9_000})


def test_run_due_without_mailbox_is_safe(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("EMAIL_USERNAME", raising=False)
    monkeypatch.setattr("core.projects.feeds.FEEDS", {})
    rep = d.run_due([], datetime(2026, 12, 27, 9, 0), send=lambda t: (True, ""), log=lambda m: None)
    assert rep["hunt"] == {"new": 0, "alerted": 0} and "not configured" in rep["replies"]["error"]
    assert d._state()["hunt_day"] == "2026-12-27"
