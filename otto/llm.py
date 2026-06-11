"""A thin wrapper around the Claude API.

Otto is designed to run two ways:

* **With a key** — set ``ANTHROPIC_API_KEY`` and Otto uses Claude for triage and
  drafting via the Messages API (including tool calling).
* **Without a key** — Otto falls back to transparent heuristics so the project
  runs, and demos, with no credentials at all.

This keeps the repo genuinely runnable for anyone who clones it, while the real
intelligence switches on the moment a key is present.
"""
from __future__ import annotations

import os
from typing import Any, Optional

# Default model. Sonnet is the sweet spot for this kind of high-volume
# triage/drafting work; swap for an Opus or Haiku model id if you prefer.
DEFAULT_MODEL = "claude-sonnet-4-6"


class LLM:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model
        self._client = None
        self._init_error: Optional[str] = None
        try:
            import anthropic  # noqa: F401

            if os.environ.get("ANTHROPIC_API_KEY"):
                self._client = anthropic.Anthropic()
            else:
                self._init_error = "ANTHROPIC_API_KEY not set"
        except ImportError:
            self._init_error = "anthropic package not installed"

    @property
    def available(self) -> bool:
        """True when real Claude calls can be made."""
        return self._client is not None

    @property
    def status(self) -> str:
        return "Claude (" + self.model + ")" if self.available else (
            "heuristic fallback — " + (self._init_error or "no client")
        )

    def complete(
        self,
        system: str,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        max_tokens: int = 1024,
    ) -> Any:
        """Call the Messages API. Caller must check ``available`` first."""
        if not self.available:
            raise RuntimeError("LLM not available; use the heuristic path instead")
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
        return self._client.messages.create(**kwargs)

    @staticmethod
    def text_of(response: Any) -> str:
        """Concatenate the text blocks of a Messages API response."""
        return "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ).strip()
