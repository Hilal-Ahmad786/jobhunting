#!/usr/bin/env python3
"""Project hunter for the agency.  From the project root:

  job_hunter_env/bin/python tools/hunt_projects.py run [--only freelancer,hn,remoteok,wwr] [--alert]
  job_hunter_env/bin/python tools/hunt_projects.py list [--min 50] [--status new] [--limit 20]
  job_hunter_env/bin/python tools/hunt_projects.py show ID
  job_hunter_env/bin/python tools/hunt_projects.py mark ID saved|pitched|won|lost|skipped [--note TEXT]
  job_hunter_env/bin/python tools/hunt_projects.py stats
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
def _load_env():
    """Telegram token/chat id live in .env; load it for headless (scheduled) runs without printing anything."""
    import os
    env = Path(os.environ.get("JH_ENV_FILE", Path(__file__).resolve().parent.parent / ".env"))
    try:
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except OSError:
        pass


_load_env()
from core.projects import runner  # noqa: E402
from core.projects.profile import ProjectProfile  # noqa: E402
from core.projects.store import STATUSES, ProjectStore  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--only", default=""); r.add_argument("--alert", action="store_true")
    l = sub.add_parser("list"); l.add_argument("--min", type=int, default=None); l.add_argument("--status", default="new")
    l.add_argument("--limit", type=int, default=20)
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    m = sub.add_parser("mark"); m.add_argument("id", type=int); m.add_argument("status", choices=STATUSES); m.add_argument("--note")
    sub.add_parser("stats")
    a = p.parse_args(argv)
    store, profile = ProjectStore(), ProjectProfile.load()
    if a.cmd == "run":
        summary = runner.run(store, profile, only=[x for x in a.only.split(",") if x] or None)
        for name, f in summary["feeds"].items():
            print(f"{name:11} fetched {f['fetched']:4}  kept {f['kept']:3}  new {f['new']:3}" + (f"  ! {f['error']}" if f["error"] else ""))
        print(f"skipped: {summary['skipped']}")
        if a.alert:
            print(f"alerted {runner.alert(store, profile.min_score)} lead(s)")
    elif a.cmd == "list":
        for x in store.top(a.min if a.min is not None else profile.min_score, a.status, a.limit):
            b = f"{x['currency']} {int(x['budget_min'] or 0)}-{int(x['budget_max'] or 0)}" if (x["budget_min"] or x["budget_max"]) else "budget ?"
            print(f"#{x['id']:<5}{x['score']:>3}%  {x['source'][:12]:12} {b:18} {(x['title'] or '')[:60]}")
    elif a.cmd == "show":
        x = store.get(a.id)
        if not x:
            print("no such lead"); return 1
        print(f"{x['title']}\n{x['url']}\n{x['source']} · {x['country']} · bids {x['bids']} · score {x['score']}%")
        print("why:", "; ".join(json.loads(x["reasons"] or "[]")), "\n"); print(x["description"][:1800])
    elif a.cmd == "mark":
        print("ok" if store.set_status(a.id, a.status, a.note) else "no such lead")
    elif a.cmd == "stats":
        print(store.counts())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
