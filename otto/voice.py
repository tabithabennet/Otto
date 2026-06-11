"""Builds a lightweight 'voice profile' from sample sent emails.

The point is simple: a reply that is correct but tonally off is slower to fix
than writing from scratch. Feeding Claude a few real examples of how you write
makes its drafts land in your voice. The same samples are surfaced as a short
style note in the heuristic path.
"""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "voice_samples.md"


class VoiceProfile:
    def __init__(self, samples: str):
        self.samples = samples

    @classmethod
    def load(cls, path: str | os.PathLike | None = None) -> "VoiceProfile":
        p = Path(path) if path else DEFAULT_PATH
        text = p.read_text(encoding="utf-8") if p.exists() else ""
        return cls(text)

    def as_prompt(self) -> str:
        if not self.samples.strip():
            return "Write warmly, plainly, and without filler. British spelling."
        return (
            "Here are examples of how the user writes. Match this voice — the "
            "cadence, the level of formality, the small habits. British spelling. "
            "Do not copy these verbatim; write a fresh reply in the same register.\n\n"
            + self.samples
        )
