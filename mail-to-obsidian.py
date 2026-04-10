#!/usr/bin/env python3
"""
mail-to-obsidian.py

Converts .eml files dropped into a watch folder into Markdown notes
in your Obsidian vault. Designed for Microsoft Outlook on macOS.

Configuration: edit the two constants below.
"""

import sys
import os
import email
import email.policy
from email.header import decode_header
from datetime import datetime
import re
import subprocess
import urllib.parse

# ── Configuration via .env ────────────────────────────────────────────────────

def load_env(env_path=None):
    """Load key=value pairs from a .env file into the environment."""
    if env_path is None:
        env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

load_env()

VAULT_FOLDER = os.path.expanduser(os.environ.get("VAULT_FOLDER", "~/your-vault/Notes/Mails"))
VAULT_NAME   = os.environ.get("VAULT_NAME", "your-vault")

if VAULT_NAME == "your-vault":
    print("Error: VAULT_NAME is not configured. Copy .env.example to .env and fill in your values.")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────────────────────


def decode_str(value):
    """Decode RFC 2047 encoded email header value."""
    if not value:
        return ""
    parts = decode_header(value)
    result = []
    for part, charset in parts:
        if isinstance(part, bytes):
            try:
                result.append(part.decode(charset or "utf-8", errors="replace"))
            except Exception:
                result.append(part.decode("utf-8", errors="replace"))
        else:
            result.append(part)
    return "".join(result)


def clean_sender(sender):
    """Extract display name from 'Name <email>' format."""
    match = re.match(r'^"?([^"<]+)"?\s*<', sender)
    if match:
        return match.group(1).strip()
    return sender.strip()


def remove_signature(text):
    """
    Remove personal email signature while keeping the quoted thread history.

    Exchange/Outlook signatures are separated by a line of underscores (________).
    Everything between the message body and the first Von:/From: block is the
    signature and gets removed. The quoted thread below is preserved.
    """
    sig_match = re.search(r'\n_{8,}', text)
    if not sig_match:
        return text

    before_sig = text[:sig_match.start()].rstrip()
    after_sig = text[sig_match.end():]

    # The thread history starts with Von:/From:/dashes after the signature block
    thread_match = re.search(r'\n(Von:|From:|-----)', after_sig)
    if thread_match:
        thread = after_sig[thread_match.start():].strip()
        return before_sig + "\n\n---\n\n" + thread

    return before_sig


def get_body(msg):
    """Extract plain text body from email message."""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                charset = part.get_content_charset() or "utf-8"
                try:
                    body = part.get_payload(decode=True).decode(charset, errors="replace")
                    break
                except Exception:
                    pass
    else:
        charset = msg.get_content_charset() or "utf-8"
        try:
            body = msg.get_payload(decode=True).decode(charset, errors="replace")
        except Exception:
            body = str(msg.get_payload())
    return body


def sanitize_filename(name):
    """Remove characters not allowed in filenames."""
    return re.sub(r'[/:\\|*?"<>]', '-', name)


def process_eml(eml_path):
    """Parse an .eml file and write it as a Markdown note to the Obsidian vault."""
    with open(eml_path, "rb") as f:
        msg = email.message_from_binary_file(f, policy=email.policy.compat32)

    subject = decode_str(msg.get("Subject", "No Subject"))
    sender_raw = decode_str(msg.get("From", "Unknown"))
    sender_name = clean_sender(sender_raw)
    date_raw = msg.get("Date", "")

    try:
        date_parsed = email.utils.parsedate_to_datetime(date_raw)
        date_str = date_parsed.strftime("%Y-%m-%d")
    except Exception:
        date_str = datetime.now().strftime("%Y-%m-%d")

    body = get_body(msg)
    body = remove_signature(body)

    file_name = sanitize_filename(f"{date_str} {subject}") + ".md"
    file_path = os.path.join(VAULT_FOLDER, file_name)

    os.makedirs(VAULT_FOLDER, exist_ok=True)

    md = f"""---
type: mail
date: {date_str}
from: {sender_name}
subject: {subject}
---

# {subject}

**From:** {sender_raw}
**Date:** {date_raw}

---

{body.strip()}
"""

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(md)

    # Delete the source .eml file after successful processing
    os.remove(eml_path)

    # Open the new note in Obsidian
    vault_folder_name = os.path.basename(VAULT_FOLDER)
    rel_path = vault_folder_name + "/" + file_name
    url = f"obsidian://open?vault={urllib.parse.quote(VAULT_NAME)}&file={urllib.parse.quote(rel_path)}"
    subprocess.run(["open", url])

    print(f"Saved: {file_name}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: mail-to-obsidian.py <file.eml> [file2.eml ...]")
        sys.exit(1)
    for path in sys.argv[1:]:
        if path.endswith(".eml") or path.endswith(".emlx"):
            process_eml(path)
        else:
            print(f"Skipped (not .eml): {path}")
