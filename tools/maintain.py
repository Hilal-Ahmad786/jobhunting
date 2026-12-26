#!/usr/bin/env python3
"""Maintenance CLI.  Run from the project root:  job_hunter_env/bin/python tools/maintain.py <command>

  repair-tracker          clean scraped noise from data/application_tracker.json
  rescore                 store match scores in the jobs table
  fake-rows               LIST demo/generated rows (no deletion)
  purge --ids 1,2,3       delete exactly those job ids (a DB backup is written first)
  log-application --title T --company C [--url U --source S --letter]
                          record an application made outside the app (merged into the app on next start/refresh)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.utils import maintenance as m  # noqa: E402

TRACKER = Path("data/application_tracker.json")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("repair-tracker"); sub.add_parser("rescore"); sub.add_parser("fake-rows")
    pu = sub.add_parser("purge"); pu.add_argument("--ids", required=True)
    la = sub.add_parser("log-application")
    la.add_argument("--title", required=True); la.add_argument("--company", required=True)
    la.add_argument("--url", default=""); la.add_argument("--source", default=""); la.add_argument("--letter", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "repair-tracker":
        apps = json.loads(TRACKER.read_text())
        n = m.repair_tracker(apps)
        if n:
            m._write_json_atomic(TRACKER, apps)
        print(f"repaired {n} tracker entries")
    elif a.cmd == "rescore":
        print(f"scored {m.rescore_database()} jobs")
    elif a.cmd == "fake-rows":
        rows = m.find_fake_rows()
        for r in rows:
            print(" | ".join(str(x) for x in r))
        print(f"{len(rows)} rows (not deleted)")
    elif a.cmd == "purge":
        ids = [int(x) for x in a.ids.split(",") if x.strip()]
        print(f"deleted {m.purge_rows(ids)} rows")
    elif a.cmd == "log-application":
        m.log_external_application(a.title, a.company, a.url, a.source, a.letter)
        print("logged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
