"""Track invoices and surface what is about to slip.

Pure logic, no model needed — this is the kind of thing an agent should do
deterministically rather than ask a language model to reason about.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .models import Invoice

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "invoices.json"


def load_invoices(path: str | Path | None = None) -> list[Invoice]:
    p = Path(path) if path else DEFAULT_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    return [Invoice.from_dict(d) for d in data]


def outstanding(invoices: list[Invoice]) -> list[Invoice]:
    return [i for i in invoices if i.status.lower() != "paid"]


def overdue(invoices: list[Invoice], today: date | None = None) -> list[Invoice]:
    today = today or date.today()
    return [i for i in outstanding(invoices) if i.days_overdue(today) > 0]


def summary(invoices: list[Invoice], today: date | None = None) -> dict:
    today = today or date.today()
    out = outstanding(invoices)
    od = overdue(invoices, today)
    total_outstanding = sum(i.amount for i in out)
    return {
        "outstanding_count": len(out),
        "outstanding_total": total_outstanding,
        "overdue": od,
        "currency": out[0].currency if out else "GBP",
    }
