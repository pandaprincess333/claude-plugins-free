# Step 1 Anki toolkit (v2.0.0)

This folder lets Claude search **your own** AnKing Step 1 deck and **your own** course files while it explains questions and writes entries. Claude never uploads your deck. It runs small search scripts on your computer and reads only the matching cards and slides.

It is used by the **step1-preclinical** plugin (or the Step 1 project template). Each student keeps their own copy of this folder.

## What you need

- The **Claude desktop app** (Mac or Windows) on a paid Claude plan
- **Anki** with the **AnKing Step 1 deck (v12)**
- The **AnkiConnect** add-on: in Anki, choose Tools → Add-ons → Get Add-ons, enter code `2055492159`, then restart Anki
- Python 3. Most Macs already have it; if the refresh says python3 is missing, run `xcode-select --install` in Terminal. On Windows, install Python from python.org and tick "Add python to PATH".

## Setup (about 5 minutes, once)

1. Put this whole `step1_anki` folder in your Documents folder. Keep the folder name `step1_anki`.
2. Open Anki, then run the refresh:
   - Mac: double-click **Refresh Step 1 Export.command**. The first time, macOS may block it: right-click the file, choose Open, then choose Open again.
   - Windows: double-click **Refresh Step 1 Export (Windows).bat**.
   - It writes `anki_step1_master.json` and `_manifest_step1.json` into this folder.
3. Optional: put course files in `courses/<Block name>/` (see the note inside `courses/`).
4. In the Claude desktop app, start a chat, choose **+ → Add folder** and pick this `step1_anki` folder.
5. Type `/step1-setup` (plugin) or "set up my Step 1 toolkit" (project). Claude checks the folder and fills in `config.json` with you: current block, your retire tags, your own yield tags.
6. Test it: ask any Step 1 question. The reply should end with an "🗂 Anki" table of your own cards.

## Keeping it fresh

Run the refresh about once a week, with Anki open. If the export is more than 7 days old, Claude's replies show a ⚠️ STALE line.
When your block changes, tell Claude ("my block is now Renal") or edit `current_block` in `config.json`.

## What's in the folder

| File | What it does |
|---|---|
| `export_anki_step1.py` | Reads your deck through AnkiConnect and writes the export file |
| `search_deck_step1.py` | The deck search Claude runs (`search`, `table`, `info`) |
| `course_search.py` | The course-material search Claude runs (`list`, `search`, `dump`) |
| `config.json` | Your settings: current block, course mode, personal/retire/yield tags |
| `Refresh Step 1 Export.command` / `(Windows).bat` | Double-click shortcuts that run the export |
| `courses/` | Your course files, one folder per block. `courses/_index/` is a cache |
| `anki_step1_master.json` | Your deck export, created by the refresh. Don't share it; it holds your review data |

## Settings in config.json

| Setting | What it does |
|---|---|
| `current_block` | Your block now (e.g. "Cardio-Pulm", or "Dedicated"). Claude weights examples toward it and searches `courses/<that name>/` first |
| `course_mode` | `on_request` (default): course folder used only when you ask, say it's for a school exam, or name a lecture. `auto`: also checked for every entry and LECTURE request |
| `personal_tag_prefix` | Tag prefix on cards you made yourself (shown as `pp`) |
| `retire_tags` | Tags you use to retire cards on purpose. Claude never suggests them for study |
| `yield_override_tags` | Your own high / mid / low yield tags; they beat AnKing's tiers |
| `missed_questions_field` | Note field where you paste missed question IDs |
| `include_step2` | `true` also exports AnKing Step 2-only cards as low-relevance background |

## How cards are labeled

- **Yield** comes from AnKing's `#Low/HighYield` tags (or your own yield tags).
- **Qs** is the number of UWorld Step 1 / UWSA / NBME questions AnKing linked to the card.
- **Relevance:** 🔴 HIGH = high yield and linked to a real question; 🟠 MED = high or mid yield, question-linked, or your own card; 🟡 LOW = everything else.
- **Systems** come from AnKing's `^Systems` and First Aid tags, falling back to Pathoma, Sketchy, B&B and Bootcamp chapter tags. About 1 in 12 cards has no system tag.

## Updating the toolkit

Replace only the `.py`, `.command`, `.bat` and `README.md` files with the new versions. Keep your `config.json`, `courses/` and export files. If a new version adds settings, Claude's setup skill adds the missing keys to your `config.json` without touching your values.

## Troubleshooting

| Message | Fix |
|---|---|
| could not reach AnkiConnect | Open Anki, check that AnkiConnect is installed, and run the refresh again |
| No AnKing Step 1 notes found | The deck isn't in the open Anki profile, or it uses older (pre-v12) tags |
| NO_DECK | You haven't run the refresh yet in this folder |
| NO_COURSES | No course folders yet; add files to `courses/<Block>/` or attach them to the chat |
| FILE_EVICTED | The folder is in iCloud and the file was offloaded. Claude handles this on its own |
| Anki block says "not reachable" | That chat isn't linked to your computer, or the folder wasn't added with + → Add folder |
