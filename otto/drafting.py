"""Draft replies in the user's voice.

Every draft is returned with status 'awaiting_review'. Otto does not send.
"""
from __future__ import annotations

from .llm import LLM
from .models import Draft, Email
from .voice import VoiceProfile


def _subject_reply(subject: str) -> str:
    return subject if subject.lower().startswith("re:") else f"Re: {subject}"


def _heuristic_draft(email: Email) -> Draft:
    first = email.sender.split("<")[0].strip().split()[0] if email.sender else "there"
    body = (
        f"Hi {first},\n\n"
        "Thanks for your email. [Otto drafted this without a model key, so it's a "
        "placeholder — set ANTHROPIC_API_KEY for a voice-matched draft.]\n\n"
        "Happy to help with this. Let me come back to you properly shortly.\n\n"
        "Best,\nTabitha"
    )
    return Draft(email.id, email.sender, _subject_reply(email.subject), body)


def draft_reply(email: Email, llm: LLM | None = None, voice: VoiceProfile | None = None) -> Draft:
    llm = llm or LLM()
    voice = voice or VoiceProfile.load()
    if not llm.available:
        return _heuristic_draft(email)

    system = (
        "You are Otto, drafting an email reply on behalf of the user. "
        "Write only the body of the reply — no subject line, no preamble, no notes. "
        "Keep it concise and ready to edit. Never invent commitments, prices, or "
        "dates the user has not made; if specifics are unknown, propose a next step "
        "instead.\n\n" + voice.as_prompt()
    )
    user = (
        f"Reply to this email.\n\nFrom: {email.sender}\nSubject: {email.subject}\n\n"
        f"{email.body}"
    )
    try:
        resp = llm.complete(
            system=system,
            messages=[{"role": "user", "content": user}],
            max_tokens=600,
        )
        body = LLM.text_of(resp) or _heuristic_draft(email).body
    except Exception:
        return _heuristic_draft(email)

    return Draft(email.id, email.sender, _subject_reply(email.subject), body)
