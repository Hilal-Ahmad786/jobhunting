import time
from core.projects import runner
from core.projects.profile import ProjectProfile, score_lead
from core.projects.store import ProjectStore

NOW = time.time()


def lead(**kw):
    base = {"source": "T", "ext_id": "1", "title": "Build Shopify online store", "description": "need ecommerce site with seo",
            "currency": "USD", "budget_min": 500, "budget_max": 1500, "budget_type": "fixed", "country": "United States",
            "bids": 3, "posted_ts": NOW - 3600, "tags": ""}
    base.update(kw)
    return base


def test_good_lead_scores_high_with_reasons():
    s = score_lead(lead(), ProjectProfile(), NOW)
    assert s.skip is None and s.score >= 80 and "E-commerce" in s.services
    assert any("Budget" in r for r in s.reasons)


def test_rejections():
    p = ProjectProfile()
    assert score_lead(lead(title="Adult website", description="porn site"), p, NOW).skip.startswith("avoid")
    assert "no matching" in score_lead(lead(title="Paint my house", description="painter"), p, NOW).skip
    assert "below" in score_lead(lead(budget_min=10, budget_max=30), p, NOW).skip
    assert "bids" in score_lead(lead(bids=99), p, NOW).skip
    assert "days old" in score_lead(lead(posted_ts=NOW - 30 * 86400), p, NOW).skip


def test_currency_conversion_ranks_budget():
    low = score_lead(lead(currency="PKR", budget_min=5000, budget_max=20000), ProjectProfile(), NOW)
    assert low.skip and "below" in low.skip       # 20000 PKR ~ $72


def test_runner_dedupes_and_survives_broken_feed(tmp_path):
    store = ProjectStore(tmp_path / "p.db")
    feeds = {"ok": lambda: ([lead(), lead(ext_id="2", title="Paint", description="painter needed")], None),
             "boom": lambda: (_ for _ in ()).throw(RuntimeError("x"))}
    first = runner.run(store, ProjectProfile(), feeds=feeds)
    again = runner.run(store, ProjectProfile(), feeds=feeds)
    assert first["feeds"]["ok"]["new"] == 1 and again["feeds"]["ok"]["new"] == 0
    assert first["feeds"]["boom"]["error"]
    store.set_status(1, "pitched")
    runner.run(store, ProjectProfile(), feeds=feeds)
    assert store.get(1)["status"] == "pitched"        # a re-run never resets your status


def test_alert_sends_once(tmp_path):
    store = ProjectStore(tmp_path / "p.db")
    runner.run(store, ProjectProfile(), feeds={"ok": lambda: ([lead()], None)})
    sent = []
    assert runner.alert(store, 50, send=lambda t: (sent.append(t) or (True, ""))) == 1
    assert runner.alert(store, 50, send=lambda t: (sent.append(t) or (True, ""))) == 0
    assert "Shopify" in sent[0]
