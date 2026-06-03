import logging
import smtplib
from email.mime.text import MIMEText

import requests

from checker.config import settings

log = logging.getLogger(__name__)


def notify(title: str, body: str, severity: str = "warning") -> None:
    """Fan-out to free channels: webhook (Discord/Slack) and optional SMTP."""
    if settings.webhook_url:
        _send_webhook(title, body, severity)
    if settings.notify_email and settings.smtp_user and settings.smtp_password:
        _send_email(title, body)
    if not settings.webhook_url and not (settings.notify_email and settings.smtp_user):
        log.info("Notification (no channel configured): %s — %s", title, body)


def _send_webhook(title: str, body: str, severity: str) -> None:
    color = {"critical": 15158332, "warning": 16776960, "info": 3447003}.get(severity, 3447003)
    # Discord-compatible embed; Slack accepts similar JSON in many setups
    payload = {
        "username": "Self-Healing K8s",
        "embeds": [
            {
                "title": title,
                "description": body[:4000],
                "color": color,
            }
        ],
    }
    try:
        r = requests.post(settings.webhook_url, json=payload, timeout=10)
        r.raise_for_status()
    except requests.RequestException as e:
        log.error("Webhook failed: %s", e)


def _send_email(subject: str, body: str) -> None:
    msg = MIMEText(body)
    msg["Subject"] = f"[Self-Healing] {subject}"
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = settings.notify_email
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(msg["From"], [settings.notify_email], msg.as_string())
    except smtplib.SMTPException as e:
        log.error("Email failed: %s", e)
