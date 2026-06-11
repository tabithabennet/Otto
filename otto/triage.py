"""Sort an inbox into action categories.

Uses Claude when available, and a transparent keyword heuristic otherwise so the
behaviour is always inspectable.
"""
from __future__ import annotations

import json
import re

from .llm import LLM
from .models import ARCHIVE, CATEGORIES, MONEY, NEEDS_REPLY, SCHEDULE, Email, TriagedEmail

SYSTEM = (
    "You are Otto, an admin assistant that triages a freelancer's inbox. "
    "Classify each email into exactly one category:\n"
    "- needs_reply: a person is expecting a written response\n"
    "- schedule: the email is about booking or moving a meeting/call\n"
    "- money: invoices, payments, receipts, billing\n"
    "- archive: newsletters, automated notifications, nothing to action\n"
    "Respond with JSON only: a list of objects with keys id, category, reason. "
    "reason is one short clause."
)

# Keyword cues for the no-key fallback. Order matters (see _heuristic).
_MONEY_OWED = re.compile(r"\b(unpaid|outstanding|overdue|statement)\b", re.I)
_INVOICE = re.compile(r"\binvoice\b", re.I)
_REMINDER = re.compile(r"\b(reminder|chase|owing)\b", re.I)
_AUTOMATED = re.compile(
    r"(no.?reply|do.?not.?reply|automated|notification|newsletter|no action needed)", re.I
)
_ENQUIRY = re.compile(
    r"\b(cost|quote|quotation|pricing|price|budget|how much|take on|project[s]?|enquir)\b", re.I
)
_SCHEDULE = re.compile(
    r"(\b\d+\s*min(?:ute)?s?\b|\bbook\b|\bcalendar\b|\bdiary\b|\bfind time\b|\bgrab\b|next week\?)",
    re.I,
)


def _heuristic(email: Email) -> TriagedEmail:
    text = f"{email.sender} {email.subject} {email.body}"
    # 1. Money that is actually owed (not just any receipt).
    if _MONEY_OWED.search(text) or (_INVOICE.search(text) and _REMINDER.search(text)):
        return TriagedEmail(email, MONEY, "outstanding invoice / payment")
    # 2. Automated mail with nothing to action.
    if _AUTOMATED.search(email.sender) or _AUTOMATED.search(text):
        return TriagedEmail(email, ARCHIVE, "automated / low priority")
    # 3. A real enquiry outranks a passing mention of a call.
    if _ENQUIRY.search(text):
        return TriagedEmail(email, NEEDS_REPLY, "an enquiry awaiting a response")
    # 4. Primarily a scheduling request.
    if _SCHEDULE.search(text):
        return TriagedEmail(email, SCHEDULE, "asks about timing")
    return TriagedEmail(email, NEEDS_REPLY, "a person awaiting a response")


def triage(emails: list[Email], llm: LLM | None = None) -> list[TriagedEmail]:
    llm = llm or LLM()
    if not llm.available:
        return [_heuristic(e) for e in emails]

    payload = [
        {"id": e.id, "from": e.sender, "subject": e.subject, "body": e.body[:1200]}
        for e in emails
    ]
    try:
        resp = llm.complete(
            system=SYSTEM,
            messages=[{"role": "user", "content": json.dumps(payload)}],
            max_tokens=800,
        )
        raw = LLM.text_of(resp)
        raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
        rows = {r["id"]: r for r in json.loads(raw)}
    except Exception:
        # Any API/parse hiccup falls back rather than failing the run.
        return [_heuristic(e) for e in emails]

    out: list[TriagedEmail] = []
    by_id = {e.id: e for e in emails}
    for e in emails:
        r = rows.get(e.id)
        if r and r.get("category") in CATEGORIES:
            out.append(TriagedEmail(by_id[e.id], r["category"], r.get("reason", "")))
        else:
            out.append(_heuristic(e))
    return out
