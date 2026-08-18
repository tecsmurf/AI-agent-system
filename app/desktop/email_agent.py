"""
EmailAgent — IMAP/SMTP email management.

Provides:
  - Connect to email (IMAP for reading, SMTP for sending)
  - Fetch inbox, read messages, search
  - Send emails with optional attachments
  - Unread count
  - Credentials from environment variables
"""

from __future__ import annotations

import email
import email.mime.text
import email.mime.multipart
import email.mime.base
import imaplib
import logging
import os
import smtplib
from datetime import datetime
from email.header import decode_header
from typing import Optional

logger = logging.getLogger("agent.desktop.email")


class EmailAgent:
    """
    Email management via IMAP (read) and SMTP (send).

    Credentials are loaded from environment variables:
      - AGENT_EMAIL: email address
      - AGENT_EMAIL_PASSWORD: password or app password
      - AGENT_IMAP_SERVER: IMAP server (default: imap.gmail.com)
      - AGENT_SMTP_SERVER: SMTP server (default: smtp.gmail.com)
      - AGENT_SMTP_PORT: SMTP port (default: 587)
    """

    def __init__(
        self,
        email_address: str = "",
        password: str = "",
        imap_server: str = "imap.gmail.com",
        smtp_server: str = "smtp.gmail.com",
        smtp_port: int = 587,
    ):
        self._email = email_address or os.getenv("AGENT_EMAIL", "")
        self._password = password or os.getenv("AGENT_EMAIL_PASSWORD", "")
        self._imap_server = imap_server
        self._smtp_server = smtp_server
        self._smtp_port = smtp_port
        self._imap: Optional[imaplib.IMAP4_SSL] = None
        self._connected = False

    @property
    def configured(self) -> bool:
        """Check if email credentials are set."""
        return bool(self._email and self._password)

    @property
    def connected(self) -> bool:
        return self._connected

    def connect(self) -> dict:
        """Connect to IMAP server."""
        if not self.configured:
            return {
                "success": False,
                "error": "Email not configured. Set AGENT_EMAIL and AGENT_EMAIL_PASSWORD env vars.",
            }

        try:
            self._imap = imaplib.IMAP4_SSL(self._imap_server)
            self._imap.login(self._email, self._password)
            self._connected = True
            logger.info(f"Connected to {self._imap_server} as {self._email}")
            return {"success": True, "email": self._email, "server": self._imap_server}
        except Exception as e:
            self._connected = False
            logger.error(f"IMAP connection failed: {e}")
            return {"success": False, "error": str(e)}

    def disconnect(self):
        """Disconnect from IMAP."""
        if self._imap:
            try:
                self._imap.logout()
            except Exception:
                pass
            self._imap = None
            self._connected = False

    def _ensure_connected(self) -> Optional[dict]:
        """Ensure IMAP connection, reconnect if needed."""
        if not self._connected:
            result = self.connect()
            if not result["success"]:
                return result
        return None

    def _decode_header_value(self, raw: str) -> str:
        """Decode email header value."""
        decoded_parts = decode_header(raw)
        result = []
        for part, charset in decoded_parts:
            if isinstance(part, bytes):
                result.append(part.decode(charset or "utf-8", errors="replace"))
            else:
                result.append(str(part))
        return " ".join(result)

    def _extract_body(self, msg: email.message.Message) -> str:
        """Extract text body from email message."""
        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or "utf-8"
                        body = payload.decode(charset, errors="replace")
                        break
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                charset = msg.get_content_charset() or "utf-8"
                body = payload.decode(charset, errors="replace")
        return body[:2000]  # Truncate for display

    def get_inbox(self, count: int = 10) -> dict:
        """Fetch recent inbox messages."""
        err = self._ensure_connected()
        if err:
            return err

        try:
            self._imap.select("INBOX")
            _, data = self._imap.search(None, "ALL")
            email_ids = data[0].split()

            # Get last N emails
            recent_ids = email_ids[-count:] if len(email_ids) > count else email_ids
            recent_ids.reverse()  # Newest first

            messages = []
            for eid in recent_ids:
                _, msg_data = self._imap.fetch(eid, "(RFC822)")
                raw = msg_data[0][1]
                msg = email.message_from_bytes(raw)

                messages.append({
                    "id": eid.decode(),
                    "from": self._decode_header_value(msg.get("From", "")),
                    "subject": self._decode_header_value(msg.get("Subject", "(no subject)")),
                    "date": msg.get("Date", ""),
                    "preview": self._extract_body(msg)[:200],
                })

            return {
                "success": True,
                "count": len(messages),
                "messages": messages,
            }
        except Exception as e:
            logger.error(f"Inbox fetch failed: {e}")
            return {"success": False, "error": str(e)}

    def read_email(self, email_id: str) -> dict:
        """Read full email by ID."""
        err = self._ensure_connected()
        if err:
            return err

        try:
            self._imap.select("INBOX")
            _, msg_data = self._imap.fetch(email_id.encode(), "(RFC822)")
            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)

            return {
                "success": True,
                "from": self._decode_header_value(msg.get("From", "")),
                "to": self._decode_header_value(msg.get("To", "")),
                "subject": self._decode_header_value(msg.get("Subject", "")),
                "date": msg.get("Date", ""),
                "body": self._extract_body(msg),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_emails(self, query: str, folder: str = "INBOX") -> dict:
        """Search emails by subject or sender."""
        err = self._ensure_connected()
        if err:
            return err

        try:
            self._imap.select(folder)
            # Search by subject
            _, data = self._imap.search(None, f'(SUBJECT "{query}")')
            subject_ids = set(data[0].split())

            # Search by sender
            _, data = self._imap.search(None, f'(FROM "{query}")')
            from_ids = set(data[0].split())

            all_ids = list(subject_ids | from_ids)[-20:]  # Max 20 results

            messages = []
            for eid in all_ids:
                _, msg_data = self._imap.fetch(eid, "(RFC822)")
                raw = msg_data[0][1]
                msg = email.message_from_bytes(raw)
                messages.append({
                    "id": eid.decode(),
                    "from": self._decode_header_value(msg.get("From", "")),
                    "subject": self._decode_header_value(msg.get("Subject", "")),
                    "date": msg.get("Date", ""),
                })

            return {
                "success": True,
                "query": query,
                "count": len(messages),
                "messages": messages,
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def count_unread(self) -> dict:
        """Count unread emails."""
        err = self._ensure_connected()
        if err:
            return err

        try:
            self._imap.select("INBOX")
            _, data = self._imap.search(None, "UNSEEN")
            count = len(data[0].split()) if data[0] else 0
            return {"success": True, "unread": count}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        html: bool = False,
    ) -> dict:
        """Send an email via SMTP."""
        if not self.configured:
            return {"success": False, "error": "Email not configured"}

        try:
            msg = email.mime.multipart.MIMEMultipart()
            msg["From"] = self._email
            msg["To"] = to
            msg["Subject"] = subject

            content_type = "html" if html else "plain"
            msg.attach(email.mime.text.MIMEText(body, content_type))

            with smtplib.SMTP(self._smtp_server, self._smtp_port) as server:
                server.starttls()
                server.login(self._email, self._password)
                server.send_message(msg)

            logger.info(f"Email sent to {to}: {subject}")
            return {"success": True, "to": to, "subject": subject}
        except Exception as e:
            logger.error(f"Send email failed: {e}")
            return {"success": False, "error": str(e)}

    def get_status(self) -> dict:
        """Return email agent status."""
        return {
            "configured": self.configured,
            "connected": self._connected,
            "email": self._email[:3] + "***" if self._email else "not set",
            "imap_server": self._imap_server,
        }
