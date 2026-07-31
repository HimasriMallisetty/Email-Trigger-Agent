# Email Trigger Agent

An agent that reads your inbox, filters out the noise, classifies what
matters using Claude, and drafts a reply — without ever sending
anything on your behalf unless you explicitly turn that on.

## How it works

1. **Fetch** — connects to your inbox via IMAP, pulls unread emails.
2. **Filter (cheap, before any AI call)** — checks each email against
   keyword and sender-domain rules in `config.py`. Only matching
   emails go any further — this is what stops the agent from burning
   API calls triaging every newsletter and promotional email.
3. **Triage (Claude)** — matching emails get sent to Claude, which
   returns a category (`urgent_action`, `meeting_request`,
   `interview`, etc.), an urgency level, a one-line summary, and a
   drafted reply if one's warranted.
4. **Act** — by default (`SEND_MODE = "draft_only"`), the draft is
   logged but never sent. If you explicitly set `SEND_MODE =
   "auto_send"`, matching replies get sent automatically via SMTP.
5. **Log** — every processed email, its classification, and what
   action was taken gets saved to a local SQLite database, so you
   have a full record to review.

## What you'll actually see

```
Checking inbox for unread emails...
Found 4 unread email(s). Filtering by trigger rules...

  Matched: "Interview confirmation - Friday 3pm" from hr@company.com
    Category: interview | Urgency: high
    Summary: HR is confirming an interview slot for Friday at 3pm.
    Suggested reply (not sent): Thank you for confirming — Friday at 3pm works well for me...

Done. 1 of 4 unread email(s) matched trigger rules and were processed.
```

The other 3 unread emails (say, a newsletter and two promotional
emails) never reached Claude at all — the keyword filter screened
them out before any API call.

## Project structure

```
email-trigger-agent/
├── main.py                    # CLI: check inbox, watch continuously, or view logs
├── config.py                  # IMAP/SMTP settings, trigger keywords, SEND_MODE
├── email_client/
│   ├── inbox_reader.py          # IMAP: fetch + parse unread emails
│   └── mailer.py                 # SMTP: sends a reply (only in auto_send mode)
├── agent/
│   └── triage_agent.py           # Claude call — classifies + drafts a reply
├── triggers/
│   └── rules.py                   # keyword/sender filtering, runs before any AI call
└── storage/
    └── log_store.py                # writes to a local SQLite file (created on first run)
```

## Setup

### 1. Generate a Gmail App Password (don't use your real password)

Gmail requires an "app password" for programs like this — your normal
login password won't work, and using it wouldn't be safe even if it did.

1. You need 2-Step Verification enabled on your Google account first
   (Google Account → Security → 2-Step Verification).
2. Go to https://myaccount.google.com/apppasswords
3. Create a new app password (name it something like "email-agent")
4. Copy the 16-character password it gives you — you'll only see it once.

### 2. Install and configure

```bash
python -m venv venv
venv\Scripts\activate       # on Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and fill in:
- `EMAIL_ADDRESS` — your Gmail address
- `EMAIL_APP_PASSWORD` — the app password from step 1 (not your real password)
- `ANTHROPIC_API_KEY` — from https://console.anthropic.com/

## How to run

**Check the inbox once:**
```bash
python main.py check
```

**Watch continuously** (checks every `POLL_INTERVAL_SECONDS`, default 60s):
```bash
python main.py watch
```
Press Ctrl+C to stop.

**View what the agent has processed so far:**
```bash
python main.py logs
```

## Enabling auto-send (do this deliberately, not by default)

Once you've run it in `draft_only` mode enough to trust what it
drafts, open `config.py` and change:
```python
SEND_MODE = "draft_only"
```
to:
```python
SEND_MODE = "auto_send"
```

I'd strongly recommend running in `draft_only` mode for a while first
and reading the logged drafts before ever turning this on — an agent
that sends real emails on your behalf needs to have earned that trust,
not been given it by default.

## Customizing trigger rules

Edit `config.py`:
```python
TRIGGER_KEYWORDS = ["urgent", "invoice", "meeting", "interview", "deadline", "action required"]
TRIGGER_SENDER_DOMAINS = []  # e.g. ["@yourcompany.com"] to always triage internal mail
```

## Limitations worth knowing (and worth saying in interviews)

- **IMAP polling, not push notifications** — the `watch` mode checks
  on an interval rather than reacting instantly to new mail. A
  production version might use Gmail's Push API (via Google Cloud
  Pub/Sub) instead, at the cost of considerably more setup complexity.
- **Plain-text body only** — `_extract_body` pulls the `text/plain`
  part of an email; HTML-only emails with no plain-text alternative
  would come through empty. Worth handling if that comes up often.
- **Keyword-based pre-filtering is simple by design** — it's fast and
  cheap, but it's not smart; an urgent email that happens not to
  contain any trigger keyword would be missed entirely. A more
  advanced version might triage everything at low cost with a smaller/
  cheaper model first, then use the current approach for anything
  that model flags as possibly important.
- **No handling of email threads/conversations** — each email is
  triaged independently; the agent doesn't look at prior messages in
  the same thread for context.

## Ideas to extend this
- Add a lightweight review step: instead of `draft_only` vs
  `auto_send` as a global switch, queue drafts and let you approve/edit
  each one before it sends
- Add Slack or Telegram notifications for `urgency: high` emails
- Swap keyword filtering for a cheap classifier pass instead of exact
  keyword matches, to catch more relevant emails
- Add attachment awareness — flag emails with attachments differently
