"""
Sends a reply via SMTP. Only ever called when config.SEND_MODE is
explicitly "auto_send" — see main.py and triage_agent.py for the
guard that keeps this from firing in the default "draft_only" mode.
"""
import smtplib
from email.mime.text import MIMEText

import config


def send_reply(to_address, subject, body, in_reply_to_message_id=None):
    msg = MIMEText(body)
    msg["From"] = config.EMAIL_ADDRESS
    msg["To"] = to_address
    msg["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"

    if in_reply_to_message_id:
        msg["In-Reply-To"] = in_reply_to_message_id
        msg["References"] = in_reply_to_message_id

    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
        server.starttls()
        server.login(config.EMAIL_ADDRESS, config.EMAIL_APP_PASSWORD)
        server.sendmail(config.EMAIL_ADDRESS, [to_address], msg.as_string())
