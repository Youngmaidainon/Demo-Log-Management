"""
Notifier service — sends alert notifications via Webhook and/or Email.
"""

import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)


async def send_alert_notification(
    rule_name: str,
    message: str,
    severity: int,
    details: dict,
) -> None:
    """Send alert notification through configured channels."""
    # Webhook notification
    if settings.alert_webhook_url:
        await _send_webhook(rule_name, message, severity, details)

    # Email notification (if SMTP is configured)
    if settings.smtp_host:
        await _send_email(rule_name, message, severity, details)


async def _send_webhook(
    rule_name: str,
    message: str,
    severity: int,
    details: dict,
) -> None:
    """Send a webhook notification (HTTP POST)."""
    payload = {
        "rule_name": rule_name,
        "message": message,
        "severity": severity,
        "details": details,
    }

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                settings.alert_webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            if response.status_code < 300:
                logger.info(f"Webhook notification sent: {rule_name}")
            else:
                logger.warning(
                    f"Webhook returned {response.status_code}: {response.text[:200]}"
                )
    except Exception as e:
        logger.error(f"Webhook notification failed: {e}")


async def _send_email(
    rule_name: str,
    message: str,
    severity: int,
    details: dict,
) -> None:
    """Send an email notification via SMTP."""
    try:
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        msg = MIMEMultipart()
        msg["From"] = settings.smtp_from
        msg["To"] = settings.smtp_from  # Default: send to self
        msg["Subject"] = f"[LogManagement Alert] {rule_name} (Severity: {severity})"

        body = f"""
Alert Rule: {rule_name}
Severity: {severity}/10
Message: {message}

Details:
{chr(10).join(f'  {k}: {v}' for k, v in details.items())}
"""
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            if settings.smtp_user and settings.smtp_password:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)

        logger.info(f"Email notification sent: {rule_name}")
    except Exception as e:
        logger.error(f"Email notification failed: {e}")
