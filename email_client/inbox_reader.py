"""
Connects to the inbox via IMAP and fetches unread emails, parsed into
plain dicts (subject, sender, body, message_id) — the rest of the app
never touches imaplib or raw email objects directly.
"""
import imaplib
import email
from email.header import decode_header

import config


def _decode_str(value):
    if value is None:
        return ""
    decoded_parts = decode_header(value)
    result = ""
    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(encoding or "utf-8", errors="ignore")
        else:
            result += part
    return result


def _extract_body(msg):
    """Pulls the plain-text body out of a possibly-multipart email."""
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            if content_type == "text/plain" and "attachment" not in disposition:
                try:
                    return part.get_payload(decode=True).decode(
                        part.get_content_charset() or "utf-8", errors="ignore"
                    )
                except Exception:
                    continue
        return ""
    else:
        try:
            return msg.get_payload(decode=True).decode(
                msg.get_content_charset() or "utf-8", errors="ignore"
            )
        except Exception:
            return ""


def fetch_unread_emails(limit=None):
    """
    Returns a list of dicts: [{"uid", "message_id", "sender", "subject", "body"}, ...]
    Does NOT mark emails as read — that's a separate explicit step
    (mark_as_read) so a crashed run doesn't silently lose unread mail.
    """
    limit = limit or config.MAX_EMAILS_PER_CHECK

    if not config.EMAIL_ADDRESS or not config.EMAIL_APP_PASSWORD:
        raise RuntimeError(
            "EMAIL_ADDRESS or EMAIL_APP_PASSWORD is not set. Add them to your .env file."
        )

    conn = imaplib.IMAP4_SSL(config.IMAP_HOST, config.IMAP_PORT)
    conn.login(config.EMAIL_ADDRESS, config.EMAIL_APP_PASSWORD)
    conn.select("INBOX")

    status, data = conn.search(None, "UNSEEN")
    if status != "OK":
        conn.logout()
        return []

    uids = data[0].split()
    uids = uids[-limit:]  # most recent N unread

    emails = []
    for uid in uids:
        status, msg_data = conn.fetch(uid, "(RFC822)")
        if status != "OK":
            continue

        raw_email = msg_data[0][1]
        msg = email.message_from_bytes(raw_email)

        emails.append({
            "uid": uid.decode(),
            "message_id": msg.get("Message-ID", ""),
            "sender": _decode_str(msg.get("From", "")),
            "subject": _decode_str(msg.get("Subject", "")),
            "body": _extract_body(msg).strip(),
        })

    conn.logout()
    return emails


def mark_as_read(uid):
    conn = imaplib.IMAP4_SSL(config.IMAP_HOST, config.IMAP_PORT)
    conn.login(config.EMAIL_ADDRESS, config.EMAIL_APP_PASSWORD)
    conn.select("INBOX")
    conn.store(uid, "+FLAGS", "\\Seen")
    conn.logout()
