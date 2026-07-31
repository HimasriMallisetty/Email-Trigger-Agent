"""
Decides whether an email is worth sending to Claude at all. Runs
BEFORE any API call — this is what keeps the agent from burning
tokens triaging every newsletter and promotional email that lands
in the inbox.
"""
import config


def matches_trigger(email_dict):
    text_to_check = (email_dict["subject"] + " " + email_dict["body"]).lower()
    sender = email_dict["sender"].lower()

    keyword_match = any(keyword.lower() in text_to_check for keyword in config.TRIGGER_KEYWORDS)
    domain_match = (
        any(domain.lower() in sender for domain in config.TRIGGER_SENDER_DOMAINS)
        if config.TRIGGER_SENDER_DOMAINS else False
    )

    # If no sender domains are configured, keyword match alone is enough.
    # If sender domains ARE configured, match on either condition.
    return keyword_match or domain_match
