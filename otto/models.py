"""Core data structures used across Otto."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


# Triage categories Otto sorts mail into.
NEEDS_REPLY = "needs_reply"
SCHEDULE = "schedule"
MONEY = "money"
ARCHIVE = "archive"

CATEGORIES = (NEEDS_REPLY, SCHEDULE, MONEY, ARCHIVE)

CATEGORY_LABELS = {
    NEEDS_REPLY: "Needs reply",
    SCHEDULE: "Schedule",
    MONEY: "Money",
    ARCHIVE: "Archive",
}


@dataclass
class Email:
    id: str
    sender: str
    subject: str
    body: str
    received: datetime

    @classmethod
    def from_dict(cls, d: dict) -> "Email":
        return cls(
            id=d["id"],
            sender=d.get("from", d.get("sender", "")),
            subject=d.get("subject", ""),
            body=d.get("body", ""),
            received=datetime.fromisoformat(d["received"]),
        )


@dataclass
class TriagedEmail:
    email: Email
    category: str
    reason: str = ""


@dataclass
class Draft:
    email_id: str
    to: str
    subject: str
    body: str
    # Otto never sends. A draft always waits for the human to review.
    status: str = "awaiting_review"


@dataclass
class Invoice:
    id: str
    client: str
    project: str
    amount: float
    currency: str
    issued: date
    due_days: int
    status: str

    @classmethod
    def from_dict(cls, d: dict) -> "Invoice":
        return cls(
            id=d["id"],
            client=d["client"],
            project=d.get("project", ""),
            amount=float(d["amount"]),
            currency=d.get("currency", "GBP"),
            issued=date.fromisoformat(d["issued"]),
            due_days=int(d.get("due_days", 14)),
            status=d.get("status", "unpaid"),
        )

    @property
    def due_date(self) -> date:
        from datetime import timedelta

        return self.issued + timedelta(days=self.due_days)

    def days_overdue(self, today: Optional[date] = None) -> int:
        today = today or date.today()
        return (today - self.due_date).days


@dataclass
class TimeSlot:
    start: datetime
    end: datetime

    def label(self) -> str:
        return f"{self.start:%a %d %b, %H:%M}–{self.end:%H:%M}"
