"""Real Gmail + Google Calendar connector.

This is a working scaffold for connecting Otto to a real Google account. It is
intentionally credential-gated: without OAuth set up it raises a clear, helpful
error rather than failing obscurely, so the mock connector stays the default for
demos.

Setup
-----
1. Create a Google Cloud project and enable the Gmail API and Calendar API.
2. Create OAuth client credentials (Desktop app) and download
   ``credentials.json`` into the repo root.
3. ``pip install google-api-python-client google-auth-oauthlib``
4. First run opens a browser to authorise; a ``token.json`` is cached after.

Scopes are deliberately minimal. ``gmail.modify`` is used to *create drafts*
only — Otto never holds a send scope, by design.
"""
from __future__ import annotations

import base64
from datetime import datetime
from email.mime.text import MIMEText
from pathlib import Path

from ..models import Email, TimeSlot
from .base import Calendar, Mailbox

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",      # read + create drafts (not send)
    "https://www.googleapis.com/auth/calendar.readonly",
]

ROOT = Path(__file__).resolve().parent.parent.parent
_SETUP_HINT = (
    "Google connector not configured. See otto/connectors/gmail.py for setup, "
    "or use the mock connector (the default) to run offline."
)


def _service(api: str, version: str):
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError as exc:  # pragma: no cover - depends on optional extras
        raise RuntimeError(
            _SETUP_HINT + " (missing google-api-python-client / google-auth-oauthlib)"
        ) from exc

    token_path = ROOT / "token.json"
    creds_path = ROOT / "credentials.json"
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif creds_path.exists():
            flow = InstalledAppFlow.from_client_secrets_file(str(creds_path), SCOPES)
            creds = flow.run_local_server(port=0)
            token_path.write_text(creds.to_json(), encoding="utf-8")
        else:
            raise RuntimeError(_SETUP_HINT)
    return build(api, version, credentials=creds)


class GmailMailbox(Mailbox):
    def __init__(self):
        self._svc = _service("gmail", "v1")

    def list_unread(self, limit: int = 25) -> list[Email]:
        res = self._svc.users().messages().list(
            userId="me", q="is:unread in:inbox", maxResults=limit
        ).execute()
        emails: list[Email] = []
        for ref in res.get("messages", []):
            msg = self._svc.users().messages().get(
                userId="me", id=ref["id"], format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
            emails.append(
                Email(
                    id=ref["id"],
                    sender=headers.get("From", ""),
                    subject=headers.get("Subject", ""),
                    body=msg.get("snippet", ""),
                    received=datetime.now(),
                )
            )
        return emails

    def save_draft(self, to: str, subject: str, body: str) -> str:
        mime = MIMEText(body)
        mime["To"] = to
        mime["Subject"] = subject
        raw = base64.urlsafe_b64encode(mime.as_bytes()).decode()
        draft = self._svc.users().drafts().create(
            userId="me", body={"message": {"raw": raw}}
        ).execute()
        return draft["id"]


class GoogleCalendar(Calendar):
    def __init__(self):
        self._svc = _service("calendar", "v3")

    def free_slots(self, after: datetime, count: int = 3) -> list[TimeSlot]:
        # A real implementation would call freebusy().query(); left as a focused
        # extension point so the scaffold stays readable.
        raise NotImplementedError(
            "Wire up calendar freebusy().query() here for live free/busy lookups."
        )
