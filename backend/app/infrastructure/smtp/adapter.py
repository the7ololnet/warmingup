from __future__ import annotations

import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage


@dataclass(frozen=True)
class SMTPConfig:
    host: str
    port: int
    username: str
    password: str
    use_tls: bool = True


class SMTPAdapter:
    """
    SMTP Auth only. No SSH. Compatible with common providers and custom MTAs.
    """

    def __init__(self, cfg: SMTPConfig):
        self._cfg = cfg

    def send(
        self,
        *,
        from_email: str,
        to_email: str,
        subject: str,
        text_body: str,
        in_reply_to: str | None = None,
        references: str | None = None,
    ) -> None:
        msg = EmailMessage()
        msg["From"] = from_email
        msg["To"] = to_email
        msg["Subject"] = subject
        if in_reply_to:
            msg["In-Reply-To"] = in_reply_to
        if references:
            msg["References"] = references
        msg.set_content(text_body)

        context = ssl.create_default_context()

        if self._cfg.use_tls:
            with smtplib.SMTP(self._cfg.host, self._cfg.port, timeout=30) as s:
                s.ehlo()
                s.starttls(context=context)
                s.ehlo()
                s.login(self._cfg.username, self._cfg.password)
                s.send_message(msg)
        else:
            # Either plain auth or implicit SSL; keep simple and default to plain here
            with smtplib.SMTP(self._cfg.host, self._cfg.port, timeout=30) as s:
                s.ehlo()
                s.login(self._cfg.username, self._cfg.password)
                s.send_message(msg)

