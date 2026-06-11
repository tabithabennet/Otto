"""Otto — the orchestrator.

Two entry points:

* :meth:`Otto.morning_run` — the deterministic pipeline used by the demo: triage
  the inbox, draft replies for what needs one, propose times for scheduling
  requests, and report on money. This always works, key or no key.

* :meth:`Otto.ask` — a genuine Claude tool-calling loop. You ask Otto something
  in natural language ("what needs my attention this morning?") and the model
  decides which tools to call. Requires ANTHROPIC_API_KEY.
"""
from __future__ import annotations

import json
from datetime import datetime

from .drafting import draft_reply
from .llm import LLM
from .models import (
    CATEGORY_LABELS,
    MONEY,
    NEEDS_REPLY,
    SCHEDULE,
    Draft,
    Email,
)
from .tracker import load_invoices, summary
from .triage import triage
from .voice import VoiceProfile
from .connectors import Calendar, Mailbox, MockCalendar, MockMailbox


class Otto:
    def __init__(
        self,
        mailbox: Mailbox | None = None,
        calendar: Calendar | None = None,
        llm: LLM | None = None,
    ):
        self.mailbox = mailbox or MockMailbox()
        self.calendar = calendar or MockCalendar()
        self.llm = llm or LLM()
        self.voice = VoiceProfile.load()
        self.invoices = load_invoices()

    # ----- deterministic pipeline -------------------------------------------

    def morning_run(self) -> dict:
        emails = self.mailbox.list_unread()
        triaged = triage(emails, self.llm)

        drafts: list[Draft] = []
        proposals: list[dict] = []
        for t in triaged:
            if t.category == NEEDS_REPLY:
                d = draft_reply(t.email, self.llm, self.voice)
                self.mailbox.save_draft(d.to, d.subject, d.body)
                drafts.append(d)
            elif t.category == SCHEDULE:
                slots = self.calendar.free_slots(datetime.now(), count=3)
                proposals.append(
                    {"email": t.email, "slots": [s.label() for s in slots]}
                )

        return {
            "triaged": triaged,
            "drafts": drafts,
            "proposals": proposals,
            "money": summary(self.invoices),
        }

    # ----- tool definitions for the Claude loop -----------------------------

    def _tools(self) -> list[dict]:
        return [
            {
                "name": "triage_inbox",
                "description": "Sort the unread inbox into needs_reply, schedule, money, archive.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "draft_reply",
                "description": "Draft a reply to a specific email by id. Saves to drafts; never sends.",
                "input_schema": {
                    "type": "object",
                    "properties": {"email_id": {"type": "string"}},
                    "required": ["email_id"],
                },
            },
            {
                "name": "check_invoices",
                "description": "Summarise outstanding and overdue invoices.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "propose_times",
                "description": "Propose free meeting slots for a scheduling request.",
                "input_schema": {
                    "type": "object",
                    "properties": {"count": {"type": "integer"}},
                },
            },
        ]

    def _run_tool(self, name: str, args: dict) -> str:
        if name == "triage_inbox":
            triaged = triage(self.mailbox.list_unread(), self.llm)
            return json.dumps(
                [
                    {"id": t.email.id, "subject": t.email.subject,
                     "category": t.category, "reason": t.reason}
                    for t in triaged
                ]
            )
        if name == "draft_reply":
            by_id = {e.id: e for e in self.mailbox.list_unread()}
            email = by_id.get(args.get("email_id"))
            if not email:
                return json.dumps({"error": "unknown email_id"})
            d = draft_reply(email, self.llm, self.voice)
            self.mailbox.save_draft(d.to, d.subject, d.body)
            return json.dumps({"status": d.status, "subject": d.subject, "body": d.body})
        if name == "check_invoices":
            s = summary(self.invoices)
            return json.dumps(
                {
                    "outstanding_count": s["outstanding_count"],
                    "outstanding_total": s["outstanding_total"],
                    "currency": s["currency"],
                    "overdue": [
                        {"id": i.id, "client": i.client, "days_overdue": i.days_overdue()}
                        for i in s["overdue"]
                    ],
                }
            )
        if name == "propose_times":
            slots = self.calendar.free_slots(datetime.now(), count=args.get("count", 3))
            return json.dumps([s.label() for s in slots])
        return json.dumps({"error": f"unknown tool {name}"})

    def ask(self, question: str, max_turns: int = 6) -> str:
        """Natural-language entry point backed by Claude tool-calling."""
        if not self.llm.available:
            raise RuntimeError(
                "Otto.ask needs ANTHROPIC_API_KEY. Use morning_run() for the offline demo."
            )
        system = (
            "You are Otto, a freelancer's admin assistant. Use the tools to answer "
            "concretely. You can triage the inbox, draft replies (which are saved for "
            "the user to review, never sent), check invoices, and propose meeting "
            "times. Be concise and end with a short, plain-English summary of what you "
            "did and what needs the user's attention."
        )
        messages: list[dict] = [{"role": "user", "content": question}]
        for _ in range(max_turns):
            resp = self.llm.complete(system, messages, tools=self._tools(), max_tokens=1200)
            if resp.stop_reason != "tool_use":
                return LLM.text_of(resp)
            messages.append({"role": "assistant", "content": resp.content})
            results = []
            for block in resp.content:
                if getattr(block, "type", None) == "tool_use":
                    out = self._run_tool(block.name, block.input or {})
                    results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": out}
                    )
            messages.append({"role": "user", "content": results})
        return "Stopped after the maximum number of tool turns."
