#!/usr/bin/env python3
"""Telegram alerts (Bot API). Token/chat id come from the environment at call time.

Setup (user): talk to @BotFather -> /newbot -> copy the token; send any message to
your new bot; the app can then detect your chat id.
The token is never logged: it is stripped from every error message.
"""

import html
import os
from typing import Dict, List, Optional, Tuple

import requests

API = "https://api.telegram.org/bot{token}/{method}"
MAX_MESSAGE = 3900   # Telegram hard limit is 4096


def _token() -> str:
    return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


def _chat_id() -> str:
    return os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def configured() -> bool:
    return bool(_token() and _chat_id())


def _redact(text: str, token: str) -> str:
    return text.replace(token, "***") if token else text


def _call(method: str, token: str, payload: Optional[dict] = None, timeout: int = 15) -> Tuple[bool, dict, str]:
    """Returns (ok, json, error). Errors never contain the token."""
    try:
        response = requests.post(API.format(token=token, method=method), json=payload or {}, timeout=timeout)
        data = response.json()
        if not data.get("ok"):
            return False, data, f"Telegram: {data.get('description', response.status_code)}"
        return True, data, ""
    except requests.RequestException as exc:
        return False, {}, _redact(f"Network error: {exc}", token)
    except ValueError:
        return False, {}, "Telegram returned an unreadable response"


def send_message(text: str, token: str = None, chat_id: str = None) -> Tuple[bool, str]:
    token, chat_id = (token or _token()), (chat_id or _chat_id())
    if not (token and chat_id):
        return False, "Telegram is not set up (Settings → API → Telegram alerts)"
    ok, _data, error = _call("sendMessage", token, {
        "chat_id": chat_id, "text": text[:4096], "parse_mode": "HTML", "disable_web_page_preview": True})
    return ok, error


def bot_name(token: str = None) -> Tuple[bool, str]:
    token = token or _token()
    ok, data, error = _call("getMe", token)
    return (True, "@" + data["result"].get("username", "?")) if ok else (False, error)


def detect_chat_id(token: str = None) -> Tuple[Optional[str], str]:
    """Find the chat id of the most recent message sent to the bot."""
    token = token or _token()
    ok, data, error = _call("getUpdates", token, {"limit": 20, "timeout": 0})
    if not ok:
        return None, error
    for update in reversed(data.get("result", [])):
        message = update.get("message") or update.get("channel_post") or {}
        chat = message.get("chat") or {}
        if chat.get("id") is not None:
            who = chat.get("first_name") or chat.get("title") or chat.get("username") or "you"
            return str(chat["id"]), who
    return None, "No messages found. Open your bot in Telegram, press Start / send it any message, then try again."


def _job_line(index: int, job: Dict, score: Optional[int] = None) -> str:
    company = job.get("company", {})
    company = company.get("name", "") if isinstance(company, dict) else str(company or "")
    location = job.get("location", {})
    place = (location.get("city") or ("Remote" if location.get("is_remote") else "")) if isinstance(location, dict) \
        else str(location or "")
    title = html.escape(job.get("title", "Untitled"))
    url = html.escape(job.get("url", ""), quote=True)
    head = f'{index}. <a href="{url}">{title}</a>' if url else f"{index}. {title}"
    if score is not None:
        badge = "\U0001F7E2" if score >= 70 else "\U0001F7E1" if score >= 50 else "\u26AA"
        head += f"  {badge} <b>{score}%</b>"
    meta = " \u00b7 ".join(html.escape(p) for p in (company, place, job.get("source", "")) if p)
    return f"{head}\n    {meta}" if meta else head


def format_new_jobs(search_name: str, jobs: List[Dict], scores: Optional[Dict[str, int]] = None,
                    max_items: int = 10) -> str:
    """`scores` maps job key (url) -> match percent; jobs should already be sorted best-first."""
    count = len(jobs)
    lines = [f"\U0001F514 <b>{count} new job{'s' if count != 1 else ''}</b> \u2014 <i>{html.escape(search_name)}</i>", ""]
    for i, job in enumerate(jobs[:max_items], start=1):
        key = (job.get("url") or "").split("#")[0].strip() or None
        lines.append(_job_line(i, job, (scores or {}).get(key) if scores else None))
    if count > max_items:
        lines.append(f"\n\u2026and {count - max_items} more in the app.")
    if scores:
        lines.append("\nReview and decide in the app \u2192 <b>Review Inbox</b>.")
    return "\n".join(lines)[:MAX_MESSAGE]
