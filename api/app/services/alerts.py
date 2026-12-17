"""Alerts to the app's owner (P4 step 10b, ADR-076, ADR-081): emailed through Resend when its key
and the owner's address are set, otherwise logged. An alert never raises: a failed send is
logged, and the caller has already recorded the event where it belongs."""

from __future__ import annotations

import httpx

from app.config import get_settings
from app.logging import get_logger

log = get_logger("alerts")
RESEND_URL = "https://api.resend.com/emails"


async def alert_owner(subject: str, text: str) -> bool:
    """Returns True when an email was sent."""
    s = get_settings()
    if not (s.resend_api_key and s.owner_alert_email):
        log.warning("owner_alert", subject=subject, text=text, sent=False)
        return False
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                RESEND_URL,
                headers={"Authorization": f"Bearer {s.resend_api_key}"},
                json={
                    "from": s.email_from,
                    "to": [s.owner_alert_email],
                    "subject": subject,
                    "text": text,
                },
            )
            r.raise_for_status()
    except httpx.HTTPError as e:
        log.error("owner_alert_failed", subject=subject, error=str(e))
        return False
    log.info("owner_alert", subject=subject, sent=True)
    return True
