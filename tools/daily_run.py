#!/usr/bin/env python3
"""Run the due background jobs once (for launchd / cron, works with the app closed).
   job_hunter_env/bin/python tools/daily_run.py [--force]
"""
import argparse
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
os.chdir(root)
sys.path.insert(0, str(root))
try:
    from dotenv import load_dotenv
    load_dotenv(root / ".env")
except ImportError:
    pass
import json  # noqa: E402


def _env_from_preferences():
    """Keys saved in the app's Settings (OpenAI, Telegram) are used when .env doesn't define them."""
    try:
        keys = json.loads((root / "data" / "preferences.json").read_text())["settings"]["api_keys"]
    except (OSError, ValueError, KeyError):
        return
    for setting, env in (("openai", "OPENAI_API_KEY"), ("telegram_token", "TELEGRAM_BOT_TOKEN"),
                         ("telegram_chat_id", "TELEGRAM_CHAT_ID")):
        if keys.get(setting) and env not in os.environ:
            os.environ[env] = keys[setting]


_env_from_preferences()
from core.utils import daily_automation  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    print(daily_automation.run_due(force=a.force))
