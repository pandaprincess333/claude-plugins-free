# step1-preclinical (free core, v3.0.0)

A USMLE Step 1 / preclerkship study workflow for the Claude desktop app. Each student connects their **own** AnKing Step 1 deck. Nothing deck- or course-related is bundled in the plugin.

## What's inside (free)

| Part | What it does |
|---|---|
| step1-core | Reasoning model (hop chain, discrimination priority), deck search, Anki block, pre-send check. Used for every Step 1 reply |
| /step1-explain | Basic question walkthrough: task + hop chain, the answer and why, educational objective, Anki block |
| /step1-full · /step1-mechanism · /step1-compare | Worked reasoning · mechanism table only · side-by-side compare |
| /step1-setup | Installs or updates the toolkit on the student's computer, fills in settings, runs a test |
| Stop hook | Desktop app / Claude Code only: blocks a reply that contains cloze syntax, or NIDs when the table script wasn't run |
| toolkit/ | The scripts copied into each student's `step1_anki` folder by /step1-setup |

## Pro add-on (step1-preclinical-pro)

Installed on top of this plugin. Adds the full walkthrough (answer-key check, answer-choice table, Gap Assessment with proposed cards), the condition, drug, physiology, anatomy and molecular entries, course-material integration and `/step1-lecture`, and `/step1-pathway` SVG cards. See the repository README for how to get it.

## Requirements (per student)

- Claude desktop app (Mac or Windows) on a paid plan, with this plugin installed
- Anki with the AnKing Step 1 deck (v12) and the AnkiConnect add-on (`2055492159`)
- Python 3 on the computer (for the weekly deck refresh)
- The `step1_anki` folder connected to the chat with + → Add folder

## Updating

Edit the skill files, bump `version` in `.claude-plugin/plugin.json` (and `VERSION` in the toolkit scripts if they changed), repackage. Students reinstall and run `/step1-setup`, which updates their scripts and adds new settings without touching their config values, courses or deck export.
