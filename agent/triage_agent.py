"""
Sends a matched email to Claude and gets back a structured triage
result: category, urgency, a one-line summary, and a suggested reply
draft. This is advisory by default — see main.py for how SEND_MODE
controls whether the draft actually gets sent.
"""
import json
import anthropic
import config

SYSTEM_PROMPT = """You triage emails. Given a subject and body, respond ONLY
with valid JSON (no markdown, no preamble) in this exact shape:

{
  "category": "one of: urgent_action, meeting_request, invoice_billing, interview, general_inquiry, other",
  "urgency": "one of: high, medium, low",
  "summary": "<one sentence summary of what this email is about>",
  "suggested_reply": "<a short, professional draft reply — or empty string if no reply is warranted (e.g. a notification, not a person asking something)>"
}

Be concise and specific. Don't invent details not present in the email."""


def triage_email(email_dict):
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    user_content = (
        f"From: {email_dict['sender']}\n"
        f"Subject: {email_dict['subject']}\n\n"
        f"Body:\n{email_dict['body'][:3000]}"  # cap length to keep costs predictable
    )

    response = client.messages.create(
        model=config.AGENT_MODEL,
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw_text = "".join(b.text for b in response.content if b.type == "text")

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "category": "other",
            "urgency": "low",
            "summary": "Could not parse triage result.",
            "suggested_reply": "",
        }
