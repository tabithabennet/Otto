"""Mock connector — runs entirely offline from JSON fixtures.

This is what makes the repo demonstrable without any credentials.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from ..models import Email, TimeSlot
from .base import Calendar, Mailbox

DATA = Path(__file__).resolve().parent.parent.parent / "data"


class MockMailbox(Mailbox):
    def __init__(self, path: str | Path | None = None):
        p = Path(path) if path else DATA / "sample_inbox.json"
        self._emails = [Email.from_dict(d) for d in json.loads(p.read_text("utf-8"))]
        self._drafts: list[dict] = []

    def list_unread(self, limit: int = 25) -> list[Email]:
        return sorted(self._emails, key=lambda e: e.received, reverse=True)[:limit]

    def save_draft(self, to: str, subject: str, body: str) -> str:
        draft_id = f"draft-{len(self._drafts) + 1:03d}"
        self._drafts.append({"id": draft_id, "to": to, "subject": subject, "body": body})
        return draft_id

    @property
    def drafts(self) -> list[dict]:
        return self._drafts


class MockCalendar(Calendar):
    def free_slots(self, after: datetime, count: int = 3) -> list[TimeSlot]:
        # Offer the next few weekday afternoons at 14:00.
        slots: list[TimeSlot] = []
        day = after.replace(hour=14, minute=0, second=0, microsecond=0) + timedelta(days=1)
        while len(slots) < count:
            if day.weekday() < 5:  # Mon–Fri
                slots.append(TimeSlot(day, day + timedelta(minutes=30)))
            day += timedelta(days=1)
        return slots
