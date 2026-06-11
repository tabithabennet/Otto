"""Connector interfaces.

Otto talks to the outside world through two small interfaces so the same agent
logic runs against mock data or a real account.
"""
from __future__ import annotations

import abc
from datetime import datetime

from ..models import Email, TimeSlot


class Mailbox(abc.ABC):
    @abc.abstractmethod
    def list_unread(self, limit: int = 25) -> list[Email]:
        ...

    @abc.abstractmethod
    def save_draft(self, to: str, subject: str, body: str) -> str:
        """Save a draft in the user's account. Returns a draft id. Never sends."""
        ...


class Calendar(abc.ABC):
    @abc.abstractmethod
    def free_slots(self, after: datetime, count: int = 3) -> list[TimeSlot]:
        ...
