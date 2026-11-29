# step2-ck (free core, v2.0.0)

A USMLE Step 2 CK / shelf study workflow for the Claude desktop app. Each student connects their **own** AnKing deck. Nothing deck-related is bundled in the plugin.

## What's inside (free)

| Part | What it does |
|---|---|
| step2-core | Decision-first reasoning model, deck search, Anki block, pre-send check. Used for every Step 2 reply |
| /explain | Basic question walkthrough: task, decision pivot, the answer and why, educational objective, Anki block |
| /full · /algorithm · /compare | Stem analysis + decision table · algorithm table only · side-by-side compare |
| /step2-setup | Installs or updates the toolkit on the student's computer, fills in settings, runs a test |
| Stop hook | Desktop app / Claude Code only: blocks a reply that contains cloze syntax, or NIDs when the table script wasn't run |
| toolkit/ | The scripts copied into each student's `step2_anki` folder by /step2-setup |

## Pro add-on (step2-ck-pro)

Installed on top of this plugin. Adds the full walkthrough (answer-choice table with trap types, Gap Assessment with proposed cards), the condition, drug, nextstep and physiology entries, and `/flowchart` SVG cards. See the repository README for how to get it.

## Requirements (per student)

- Claude desktop app (Mac or Windows) on a paid plan, with this plugin installed
- Anki with the AnKing deck (v12, Step 2 tags) and the AnkiConnect add-on (`2055492159`)
- Python 3 on the computer (for the weekly deck refresh)
- The `step2_anki` folder connected to the chat with + → Add folder

## Updating

Edit the skill files, bump `version` in `.claude-plugin/plugin.json` (and `VERSION` in the toolkit scripts if they changed), repackage. Students reinstall and run `/step2-setup`, which updates their scripts and adds new settings without touching their config values or deck export.
