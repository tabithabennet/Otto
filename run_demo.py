#!/usr/bin/env python3
"""Otto demo.

    python run_demo.py            # offline mock inbox; Claude if ANTHROPIC_API_KEY is set
    python run_demo.py --ask "what needs my attention this morning?"

The mock run works with no credentials at all.
"""
from __future__ import annotations

import argparse

from otto import LLM, Otto
from otto.models import CATEGORY_LABELS


def _rule(title: str) -> None:
    print("\n" + title)
    print("-" * len(title))


def morning(otto: Otto) -> None:
    print(f"Otto · engine: {otto.llm.status}")
    report = otto.morning_run()

    _rule("Inbox triage")
    for t in report["triaged"]:
        label = CATEGORY_LABELS[t.category]
        print(f"  [{label:<11}] {t.email.subject}")
        if t.reason:
            print(f"               ↳ {t.reason}")

    _rule(f"Drafts prepared ({len(report['drafts'])}) — awaiting your review")
    for d in report["drafts"]:
        print(f"  → {d.to}")
        print(f"    {d.subject}")
        for line in d.body.splitlines():
            print(f"    | {line}")
        print()

    if report["proposals"]:
        _rule("Scheduling")
        for p in report["proposals"]:
            print(f"  {p['email'].subject}")
            for s in p["slots"]:
                print(f"    • {s}")

    _rule("Money")
    m = report["money"]
    print(f"  Outstanding: {m['currency']} {m['outstanding_total']:.0f} "
          f"across {m['outstanding_count']} invoice(s)")
    for i in m["overdue"]:
        print(f"  ⚠ {i.id} — {i.client} — {i.days_overdue()} days overdue")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ask", help="Ask Otto in natural language (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()

    otto = Otto()
    if args.ask:
        if not otto.llm.available:
            print("--ask needs ANTHROPIC_API_KEY. Running the offline demo instead.\n")
            morning(otto)
        else:
            print(otto.ask(args.ask))
    else:
        morning(otto)


if __name__ == "__main__":
    main()
