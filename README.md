# Outlook to Obsidian

Save Microsoft Outlook emails as Markdown notes in your Obsidian vault — including the full thread history, without the sender signature.

**Platform:** macOS  
**Works with:** New Microsoft Outlook for Mac (post-2023), Obsidian

---

## How it works

```
Outlook email
     │
     │  Drag & Drop
     ▼
~/Mail-Drop/            ← watch folder in your home directory
     │
     │  Automator Folder Action (triggers automatically)
     ▼
mail-to-obsidian.py     ← parses the .eml file
     │
     │  writes Markdown note + opens Obsidian
     ▼
Obsidian vault
```

**Why drag & drop instead of AppleScript?**  
The new Outlook for Mac no longer supports AppleScript for reading selected messages, and copying to clipboard doesn't produce plain text. Dragging an email to Finder creates a standard `.eml` file that can be reliably parsed.

---

## Requirements

- macOS (Automator is pre-installed)
- Python 3 (pre-installed on macOS)
- Microsoft Outlook for Mac
- Obsidian

---

## Setup

### 1. Configure the script

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

```ini
# Absolute path to the folder inside your vault where mail notes should be saved
VAULT_FOLDER=/Users/yourname/your-vault/Notes/Mails

# Vault name exactly as shown in Obsidian
VAULT_NAME=your-vault
```

The `.env` file is listed in `.gitignore` and will not be committed.

### 2. Place the script

Copy `mail-to-obsidian.py` somewhere permanent, for example:

```bash
cp mail-to-obsidian.py ~/mail-to-obsidian.py
chmod +x ~/mail-to-obsidian.py
```

### 3. Create the watch folder

```bash
mkdir -p ~/Mail-Drop
```

> Tip: drag this folder into the Finder sidebar for quick access.

### 4. Install the Automator Folder Action

A pre-built workflow is included in the repo.

**Option A — Install from repo (easiest):**

1. Double-click `Mail to Obsidian.workflow` in Finder
2. macOS will ask to install it — confirm
3. Open **Automator** → **Folder Actions Setup** and make sure it is attached to `~/Mail-Drop`

**Option B — Build manually:**

1. Open **Automator** (`Cmd+Space` → "Automator")
2. Choose **New Document** → **Folder Action**
3. In the top-right dropdown, select your **`Mail-Drop`** folder
4. Search for **"Run Shell Script"** in the action library and drag it into the workflow
5. Set **"Pass input"** to **"as arguments"**
6. Replace the script content with:

```bash
for f in "$@"; do
    python3 ~/mail-to-obsidian.py "$f"
done
```

7. Save as `Mail to Obsidian`

The Folder Action is now active. Any `.eml` file dropped into `~/Mail-Drop` will be processed automatically.

---

## Usage

1. Click an email in Outlook to select it
2. **Drag it** into `~/Mail-Drop` in Finder
3. The script runs automatically
4. Obsidian opens with the new note

---

## Output

Notes are saved as `YYYY-MM-DD Subject.md` with the following structure:

```markdown
---
type: mail
date: 2026-04-10
from: Jane Doe
subject: Project update
---

# Project update

**From:** Jane Doe <jane@example.com>
**Date:** Thu, 10 Apr 2026 09:00:00 +0200

---

Hi,

message body here...

---

Von: Previous Sender
...
[quoted thread history]
```

**What gets processed:**
- Sender, date, subject → YAML frontmatter
- Full message body including quoted thread history
- Personal signature (lines of underscores + name/phone block) → removed
- Quoted thread history → preserved, separated by `---`
- Source `.eml` file → deleted after successful processing

---

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| Nothing happens after drag | Folder Action not enabled | Automator → Manage Folder Actions → check it's active |
| Note doesn't open in Obsidian | Wrong vault name | Check `VAULT_NAME` in the script matches exactly |
| Signature not removed | Different separator in your org | Adjust `remove_signature()` — look for the pattern Outlook uses |
| `.eml` stays in folder | Script error | Run manually: `python3 ~/mail-to-obsidian.py ~/Mail-Drop/file.eml` and read the error |
| Thread history missing | Outlook only saved top email | Normal — the thread is quoted in the body and will be included |

---

## License

MIT
