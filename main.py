"""
Email Trigger Agent — CLI entry point.

Usage:
    python main.py check              # check inbox once, process matching emails
    python main.py watch               # check repeatedly, every POLL_INTERVAL_SECONDS
    python main.py logs                # view recently processed emails
"""
import sys
import time

import config
from email_client.inbox_reader import fetch_unread_emails, mark_as_read
from email_client.mailer import send_reply
from triggers.rules import matches_trigger
from agent.triage_agent import triage_email
from storage import log_store


def process_inbox():
    print("Checking inbox for unread emails...")
    emails = fetch_unread_emails()

    if not emails:
        print("No unread emails.")
        return

    print(f"Found {len(emails)} unread email(s). Filtering by trigger rules...")

    matched_count = 0
    for email_dict in emails:
        if not matches_trigger(email_dict):
            continue

        matched_count += 1
        print(f"\n  Matched: \"{email_dict['subject']}\" from {email_dict['sender']}")

        triage_result = triage_email(email_dict)
        print(f"    Category: {triage_result['category']} | Urgency: {triage_result['urgency']}")
        print(f"    Summary: {triage_result['summary']}")

        action_taken = "draft_only"

        if config.SEND_MODE == "auto_send" and triage_result["suggested_reply"]:
            # Extract a plain email address from a "Name <email@x.com>" style sender
            sender_email = email_dict["sender"]
            if "<" in sender_email and ">" in sender_email:
                sender_email = sender_email.split("<")[1].split(">")[0]

            try:
                send_reply(
                    sender_email,
                    email_dict["subject"],
                    triage_result["suggested_reply"],
                    in_reply_to_message_id=email_dict["message_id"],
                )
                action_taken = "auto_sent"
                print("    -> Reply sent automatically (SEND_MODE=auto_send).")
            except Exception as exc:
                action_taken = f"send_failed: {exc}"
                print(f"    -> Failed to send reply: {exc}")
        else:
            if triage_result["suggested_reply"]:
                print(f"    Suggested reply (not sent): {triage_result['suggested_reply'][:150]}...")

        log_store.log_processed_email(email_dict, triage_result, action_taken)
        mark_as_read(email_dict["uid"])

    print(f"\nDone. {matched_count} of {len(emails)} unread email(s) matched trigger rules and were processed.")


def cmd_watch():
    print(f"Watching inbox every {config.POLL_INTERVAL_SECONDS} seconds. Press Ctrl+C to stop.\n")
    try:
        while True:
            process_inbox()
            print(f"\nSleeping for {config.POLL_INTERVAL_SECONDS}s...\n")
            time.sleep(config.POLL_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nStopped watching.")


def cmd_logs():
    entries = log_store.get_recent()
    if not entries:
        print("No processed emails logged yet.")
        return

    for entry in entries:
        print(f"[{entry['id']}] {entry['timestamp']}")
        print(f"    From: {entry['sender']} | Subject: {entry['subject']}")
        print(f"    {entry['category']} / {entry['urgency']} — {entry['summary']}")
        print(f"    Action: {entry['action_taken']}\n")


def main():
    log_store.init_db()

    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1]
    if command == "check":
        process_inbox()
    elif command == "watch":
        cmd_watch()
    elif command == "logs":
        cmd_logs()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
