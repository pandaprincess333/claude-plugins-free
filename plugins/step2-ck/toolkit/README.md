# Step 2 CK Anki toolkit (v1.0.0)

This folder lets Claude search **your own** AnKing deck while it explains questions and writes entries for Step 2 CK and the shelf exams. Claude never uploads your deck. It runs a small search script on your computer and reads only the matching cards.

It is used by the **step2-ck** plugin. Each student keeps their own copy of this folder.

## What you need

- The **Claude desktop app** (Mac or Windows) on a paid Claude plan
- **Anki** with the **AnKing deck (v12)**, including its Step 2 cards (#AK_Step2_v12 tags)
- The **AnkiConnect** add-on: in Anki, choose Tools → Add-ons → Get Add-ons, enter code `2055492159`, then restart Anki
- Python 3. Most Macs already have it; if the refresh says python3 is missing, run `xcode-select --install` in Terminal. On Windows, install Python from python.org and tick "Add python to PATH".

## Setup (about 5 minutes, once)

1. Put this whole `step2_anki` folder in your Documents folder. Keep the folder name `step2_anki`.
2. Open Anki, then run the refresh:
   - Mac: double-click **Refresh Step 2 Export.command**. The first time, macOS may block it: right-click the file, choose Open, then choose Open again.
   - Windows: double-click **Refresh Step 2 Export (Windows).bat**.
   - It writes `anki_step2_master.json` and `_manifest.json` into this folder.
3. In the Claude desktop app, start a chat, choose **+ → Add folder** and pick this `step2_anki` folder.
4. Type `/step2-setup`. Claude checks the folder and fills in `config.json` with you: current rotation, your retire tags, your own yield tags.
5. Test it: ask any Step 2 question. The reply should end with an "🗂 Anki" table of your own cards.

## Keeping it fresh

Run the refresh about once a week, with Anki open. If the export is more than 7 days old, Claude's replies show a ⚠️ STALE line.
When your rotation changes, tell Claude ("I'm on Surgery now") or edit `current_rotation` in `config.json`.

## What's in the folder

| File | What it does |
|---|---|
| `export_anki_step2.py` | Reads your deck through AnkiConnect and writes the export file |
| `search_deck.py` | The deck search Claude runs (`search`, `table`, `info`) |
| `config.json` | Your settings: current rotation, personal/retire/yield tags |
| `Refresh Step 2 Export.command` / `(Windows).bat` | Double-click shortcuts that run the export |
| `anki_step2_master.json` | Your deck export, created by the refresh. Don't share it; it holds your review data |

## How cards are labeled

- **Source:** s2 = Step 2 / shelf card · sp = SketchyPharm · bc = Bootcamp · sm = SketchyMicro · s1 = other Step 1 · s3 = Step 3 · pp = your own card.
- **Yield** comes from AnKing's yield tags (or your own yield tags, which win).
- **Shelf** comes from AnKing's `!Shelf` tags (IM, Surgery, Neuro, Psych, Peds, ObGyn, FM, EM).
- **Relevance:** 🔴 HIGH = high-yield Step 2 card; 🟠 MED = other Step 2 card, or a high/mid SketchyPharm or Bootcamp card; 🟡 LOW = Step 1 background.
