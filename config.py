"""
Central settings. Change IMAP/SMTP details, polling interval, or the
send mode here without touching client/agent/trigger logic.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Email account (IMAP for reading, SMTP for optional sending) ---
EMAIL_ADDRESS = os.environ.get("EMAIL_ADDRESS", "")
EMAIL_APP_PASSWORD = os.environ.get("EMAIL_APP_PASSWORD", "")  # NOT your real password — see README

IMAP_HOST = os.environ.get("IMAP_HOST", "imap.gmail.com")
IMAP_PORT = 993

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = 587

# --- Polling ---
POLL_INTERVAL_SECONDS = 60   # how often to check for new mail in "watch" mode
MAX_EMAILS_PER_CHECK = 10    # safety cap per polling cycle

# --- Safety: how the agent handles replies ---
# "draft_only"  -> writes a suggested reply to the log/DB, never sends. SAFE DEFAULT.
# "auto_send"   -> actually sends the drafted reply via SMTP. Use deliberately, not by default.
SEND_MODE = "draft_only"

# --- Trigger rules (cheap filtering BEFORE any email reaches Claude) ---
# Only emails matching at least one of these get triaged by the AI —
# this keeps API usage proportional to emails that actually matter.
TRIGGER_KEYWORDS = ["urgent", "invoice", "meeting", "interview", "deadline", "action required"]
TRIGGER_SENDER_DOMAINS = []  # e.g. ["@client-company.com"] — leave empty to ignore this filter

# --- Anthropic ---
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-4-6")

DB_PATH = "email_agent_log.db"
