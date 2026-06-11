# Otto

A personal admin assistant for a freelance practice. Otto triages an inbox,
drafts replies in your own voice, and keeps invoices and deadlines from slipping
— an LLM agent that does the gathering, sorting, and drafting, and leaves the
sending to you.

It is built to demonstrate three things I find interesting: giving a language
model reliable access to tools, keeping an agent grounded in real context, and
designing the human handoff so a person stays in control of anything that
actually gets sent.

> **Status:** working personal project. The inbox triage and voice-matched
> drafting are the core; invoice/calendar tracking and a voice interface are at
> the stages noted in [Build status](#build-status). Nothing here sends email on
> your behalf — by design, Otto only ever prepares drafts for review.

---

## Why it exists

Running a freelance practice means living in your inbox. Between client threads,
invoices to chase, and constant scheduling, the admin quietly eats the hours
that should go into building things. Otto is an attempt to hand that overhead to
an agent that understands the context of the work and can act on it — without
ever taking an irreversible action without me.

## What it does

- **Triages the inbox** into _needs reply_, _schedule_, _money_, and _archive_,
  so the first pass through email takes seconds.
- **Drafts replies in my voice**, grounded in examples of how I actually write,
  so drafts read as mine and are ready to edit rather than rewrite.
- **Tracks invoices and deadlines**, flagging what is outstanding or overdue.
- **Proposes meeting times** for scheduling requests against the calendar.

Everything that has consequences — a sent email, a confirmed meeting — is
proposed, not executed.

---

## Quick start

Otto runs **with no credentials at all** against a mock inbox, so you can see it
work in one command:

```bash
git clone https://github.com/tabithabennet/otto.git
cd otto
python run_demo.py
```

You'll get a full morning run: triage, prepared drafts, proposed meeting slots,
and an invoice summary, all from the sample data in `data/`.

### Switch on the real model

Set an Anthropic API key and Otto uses Claude for triage and drafting, and
unlocks the natural-language tool-calling interface:

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...

python run_demo.py
python run_demo.py --ask "what needs my attention this morning?"
```

With a key, `--ask` runs a genuine tool-calling loop: Claude decides when to
triage, draft, check invoices, or propose times, and hands back a short summary.

---

## How it works

```
            ┌─────────────┐      reads        ┌──────────────────────┐
  Inbox ───▶│  Connector  │──────────────────▶│  Triage              │
            │ (mock/Gmail)│                    │  needs_reply / sched │
            └─────────────┘                    │  / money / archive   │
                  ▲                            └──────────┬───────────┘
                  │ saves drafts                          │
                  │ (never sends)              ┌──────────▼───────────┐
                  └────────────────────────────│  Draft (voice-matched)│
                                               │  Propose times        │
                                               │  Track invoices       │
                                               └──────────┬───────────┘
                                                          │
                                                  Awaiting your review
```

- **`otto/agent.py`** — orchestrates the pipeline and hosts the Claude
  tool-calling loop (`Otto.ask`).
- **`otto/triage.py`** — classifies mail. Claude when a key is present, a
  transparent keyword heuristic otherwise.
- **`otto/drafting.py`** — writes replies grounded in `data/voice_samples.md`.
- **`otto/tracker.py`** — deterministic invoice/deadline logic (no model needed).
- **`otto/llm.py`** — thin Claude wrapper that degrades gracefully with no key.
- **`otto/connectors/`** — `mock.py` (offline fixtures) and `gmail.py` (real
  Gmail + Calendar, credential-gated).

### A note on the design

The model is used where judgement helps (categorising mail, writing in a voice)
and kept out of where it doesn't (counting days a invoice is overdue). The Gmail
connector deliberately requests `gmail.modify` — enough to **create drafts**, not
to send. That boundary is the point.

---

## Using your real inbox

The Gmail/Calendar connector is a working scaffold. To wire it up:

1. Create a Google Cloud project; enable the Gmail and Calendar APIs.
2. Create OAuth client credentials (Desktop app); save `credentials.json` in the
   repo root.
3. `pip install google-api-python-client google-auth-oauthlib`
4. Swap the mock connector for the Gmail one when constructing `Otto`:

```python
from otto import Otto
from otto.connectors.gmail import GmailMailbox

otto = Otto(mailbox=GmailMailbox())
report = otto.morning_run()
```

`credentials.json` and `token.json` are git-ignored — never commit them.

---

## Build status

| Module | What it does | Status |
| --- | --- | --- |
| Inbox triage | Sorts mail into reply / schedule / money / archive | **Live** |
| Voice-matched drafting | Replies grounded in my own writing | **Live** |
| Invoice & deadline tracking | Flags outstanding and overdue | **In progress** |
| Calendar reasoning | Proposes meeting times | **In progress** |
| Voice interface | Speak to Otto for hands-free days | **Planned** |

---

## Tests

```bash
python tests/test_triage.py     # runs with no API key
```

## Project layout

```
otto/
├── run_demo.py            # one-command demo
├── otto/
│   ├── agent.py           # orchestration + Claude tool-calling loop
│   ├── triage.py          # inbox classification
│   ├── drafting.py        # voice-matched replies
│   ├── tracker.py         # invoice/deadline logic
│   ├── voice.py           # style profile from sample emails
│   ├── llm.py             # Claude wrapper (graceful no-key fallback)
│   ├── models.py          # dataclasses
│   └── connectors/        # mock + Gmail/Calendar
├── data/                  # sample inbox, invoices, voice samples
└── tests/
```

## License

MIT — see [LICENSE](LICENSE).
