"""
Transactional email via Resend (HTTPS) — admin notification on new signup only.
No user-facing email; no password reset.
"""
from datetime import datetime
import logging
import os
import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

NOTIFICATION_EMAIL = "alpheusjustice@gmail.com"
RESEND_ENDPOINT = "https://api.resend.com/emails"


class EmailService:
    def __init__(self):
        self.app_name = "SAS Code Analyzer"

    def _read_resend_config(self) -> dict:
        return {
            "api_key": os.getenv("RESEND_API_KEY", "").strip(),
            "from_email": os.getenv("RESEND_FROM_EMAIL", "").strip(),
        }

    def _send_via_resend(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        plain_text: str,
    ) -> bool:
        cfg = self._read_resend_config()
        api_key = cfg["api_key"]
        sender = cfg["from_email"]

        if not api_key:
            logger.error("RESEND_API_KEY missing — cannot send mail")
            return False
        if not sender:
            logger.error("RESEND_FROM_EMAIL missing — cannot send mail")
            return False

        logger.info(
            "Using Resend API — to=%s subject=%s from=%s",
            to_email,
            subject[:100],
            sender,
        )

        try:
            resp = requests.post(
                RESEND_ENDPOINT,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": sender,
                    "to": [to_email],
                    "subject": subject,
                    "html": html_content,
                    "text": plain_text,
                },
                timeout=30,
            )

            if resp.status_code not in (200, 201):
                logger.error(
                    "Resend API error HTTP %s for to=%s: %s",
                    resp.status_code,
                    to_email,
                    resp.text[:2000],
                )
                try:
                    logger.error("Resend error JSON: %s", resp.json())
                except Exception:
                    pass
                return False

            try:
                rid = resp.json().get("id", "(no id)")
            except Exception:
                rid = "(parse failed)"
            logger.info("Email sent successfully via Resend to=%s message_id=%s", to_email, rid)
            return True
        except Exception as e:
            logger.exception("Resend delivery failed to %s: %s", to_email, e)
            return False

    def send_new_user_pending_notification(
        self,
        new_user_email: str,
        username: str,
    ) -> bool:
        """
        Single transactional email when someone registers — TO notification inbox only.
        """
        dest = os.getenv("NOTIFICATION_EMAIL", NOTIFICATION_EMAIL).strip()
        if not dest:
            logger.error("NOTIFICATION_EMAIL unset — skipping admin signup alert")
            return False

        ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
        subject = "New user pending approval"
        plain = (
            "A new user registered and awaits admin approval.\n\n"
            f"Email: {new_user_email}\n"
            f"Username: {username}\n"
            f"Time: {ts}\n"
        )

        cfg_app = os.getenv("APP_URL", "").strip().rstrip(",")
        dash = (cfg_app.rstrip("/") + "/admin.html") if cfg_app else "(configure APP_URL for dashboard link)"

        html_content = f"""
<html>
<body style="font-family: Arial, sans-serif; color: #333;">
    <h2>New user pending approval</h2>
    <p><strong>Email:</strong> {new_user_email}<br/>
    <strong>Username:</strong> {username}<br/>
    <strong>Registered (UTC):</strong> {ts}</p>
    <p>Approve this user in the admin dashboard:<br/><a href="{dash}">{dash}</a></p>
</body>
</html>
"""

        return self._send_via_resend(dest, subject, html_content, plain)

    send_registration_notification_email = send_new_user_pending_notification


email_service = EmailService()
