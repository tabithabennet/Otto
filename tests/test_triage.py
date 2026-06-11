"""Smoke tests that run with no API key (pure heuristic path)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from otto.connectors import MockMailbox
from otto.llm import LLM
from otto.models import ARCHIVE, MONEY, NEEDS_REPLY, SCHEDULE
from otto.triage import triage
from otto.tracker import load_invoices, overdue


def _categories():
    # Force the heuristic path regardless of environment.
    llm = LLM()
    llm._client = None
    emails = MockMailbox().list_unread()
    return {t.email.id: t.category for t in triage(emails, llm)}


def test_money_detected():
    cats = _categories()
    assert cats["m-005"] == MONEY  # unpaid statement reminder


def test_schedule_detected():
    cats = _categories()
    assert cats["m-003"] == SCHEDULE  # "grab 30 minutes next week"


def test_enquiry_needs_reply():
    cats = _categories()
    assert cats["m-001"] == NEEDS_REPLY  # human enquiry


def test_automated_archived():
    cats = _categories()
    assert cats["m-006"] == ARCHIVE  # noreply harvard automated


def test_overdue_invoice():
    od = {i.id for i in overdue(load_invoices())}
    assert "INV-2026-014" in od  # issued 21 May, 14-day terms


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all tests passed")
