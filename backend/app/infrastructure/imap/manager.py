from __future__ import annotations

import email
import imaplib
import ssl
from dataclasses import dataclass
from email.header import decode_header, make_header

import socks  # PySocks


@dataclass(frozen=True)
class ProxyConfig:
    proxy_type: str  # socks5 or http
    host: str
    port: int
    username: str | None = None
    password: str | None = None


def _decode_subject(raw: str | None) -> str:
    if not raw:
        return ""
    return str(make_header(decode_header(raw)))


class ProxyIMAP4_SSL(imaplib.IMAP4_SSL):
    """
    Per-connection proxy support without socks.set_default_proxy (global).
    """

    def __init__(
        self,
        host: str,
        port: int,
        *,
        proxy: ProxyConfig | None,
        ssl_context: ssl.SSLContext | None = None,
    ):
        self._proxy = proxy
        super().__init__(host=host, port=port, ssl_context=ssl_context)

    def open(self, host: str = "", port: int = imaplib.IMAP4_PORT) -> None:  # type: ignore[override]
        host = host or self.host
        port = port or self.port

        if self._proxy is None:
            return super().open(host, port)

        proxy_type = self._proxy.proxy_type.lower()
        if proxy_type == "socks5":
            ptype = socks.SOCKS5
        elif proxy_type == "http":
            ptype = socks.HTTP
        else:
            raise ValueError(f"Unsupported proxy_type: {self._proxy.proxy_type}")

        sock = socks.socksocket()
        sock.set_proxy(
            proxy_type=ptype,
            addr=self._proxy.host,
            port=self._proxy.port,
            username=self._proxy.username,
            password=self._proxy.password,
        )
        sock.settimeout(self.timeout)
        sock.connect((host, port))

        # wrap in SSL
        context = self.ssl_context if hasattr(self, "ssl_context") and self.ssl_context else ssl.create_default_context()
        self.sock = context.wrap_socket(sock, server_hostname=host)
        self.file = self.sock.makefile("rb")


class IMAPManager:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str,
        password: str,
        proxy: ProxyConfig | None = None,
    ):
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._proxy = proxy

    def _connect(self) -> ProxyIMAP4_SSL:
        ctx = ssl.create_default_context()
        imap = ProxyIMAP4_SSL(self._host, self._port, proxy=self._proxy, ssl_context=ctx)
        imap.login(self._username, self._password)
        return imap

    def move_spam_to_inbox_mark_safe(self) -> int:
        """
        Best-effort: move all messages in Spam/Junk to INBOX and flag them.
        Exact folder names vary by provider.
        """
        moved = 0
        with self._connect() as imap:
            spam_folders = ["Spam", "Junk", "[Gmail]/Spam"]
            inbox = "INBOX"
            for folder in spam_folders:
                try:
                    imap.select(folder)
                    typ, data = imap.search(None, "ALL")
                    if typ != "OK":
                        continue
                    ids = data[0].split()
                    for msg_id in ids:
                        # move by copy+delete for widest compatibility
                        imap.copy(msg_id, inbox)
                        imap.store(msg_id, "+FLAGS", "\\Deleted")
                        moved += 1
                    imap.expunge()
                except Exception:
                    continue
        return moved

    def fetch_unseen_messages(self, mailbox: str = "INBOX", limit: int = 10) -> list[dict]:
        """
        Returns parsed messages suitable for AI reply generation.
        """
        out: list[dict] = []
        with self._connect() as imap:
            imap.select(mailbox)
            typ, data = imap.search(None, "UNSEEN")
            if typ != "OK":
                return out
            ids = data[0].split()[-limit:]
            for msg_id in reversed(ids):
                typ, msg_data = imap.fetch(msg_id, "(RFC822)")
                if typ != "OK" or not msg_data:
                    continue
                raw = msg_data[0][1]
                msg = email.message_from_bytes(raw)

                from_addr = email.utils.parseaddr(msg.get("From", ""))[1]
                subject = _decode_subject(msg.get("Subject"))
                message_id = msg.get("Message-ID")
                references = msg.get("References")

                body_text = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        ctype = part.get_content_type()
                        disp = str(part.get("Content-Disposition") or "")
                        if ctype == "text/plain" and "attachment" not in disp.lower():
                            payload = part.get_payload(decode=True) or b""
                            body_text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                            break
                else:
                    payload = msg.get_payload(decode=True) or b""
                    body_text = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")

                out.append(
                    {
                        "from_email": from_addr,
                        "subject": subject,
                        "body_text": body_text[:4000],
                        "message_id": message_id,
                        "references": references,
                    }
                )
        return out

