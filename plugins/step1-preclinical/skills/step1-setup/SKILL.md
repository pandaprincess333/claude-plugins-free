---
name: step1-setup
description: First-time setup and maintenance for the step1-preclinical workflow. Use when the student types /step1-setup, says they are new to the plugin, asks to set up, check, update or repair their step1_anki toolkit, connect their Anki deck, add course material, or change their settings (current block, course mode, personal, retire or yield tags). Installs or updates the toolkit scripts on their computer, fills in config.json with them and runs a test search.
---

# Step 1 setup and maintenance

This is a logistics workflow: no Anki block. Speak plainly; don't show file paths or commands unless the student asks. Ask with AskUserQuestion when it's available, otherwise in plain text, one short question at a time.

The plugin carries the current toolkit in its `toolkit/` folder, two levels up from this skill's base directory (`<skill base>/../../toolkit/`): `search_deck_step1.py`, `course_search.py`, `export_anki_step1.py`, `config.json` (defaults), `README.md`, `Refresh Step 1 Export.command`, `Refresh Step 1 Export (Windows).bat`, `courses/HOW TO ADD COURSE FILES.txt`. Read the plugin's toolkit version from the `VERSION = "…"` line in its `search_deck_step1.py`.

Run commands on the student's computer as step1-core §1 describes (device_bash when present, otherwise Bash on their own computer).

## 1. Find the toolkit folder

Run the step1-core §1 locator with `info` instead of `search`.
- Found → note its `Toolkit version`, export date and Settings line, then go to step 3.
- `NO_TOOLKIT` and no computer tools at all → tell the student this chat has to be opened in the Claude desktop app on the computer where Anki lives, then stop.
- `NO_TOOLKIT` with computer tools → step 2.

## 2. Install the toolkit (new students)

1. Ask where to put it; default: a new folder `step1_anki` in Documents. If an existing step1_anki folder is somewhere else, ask them to connect it with + → Add folder instead and go back to step 1.
2. Get access: request access to the Documents folder (device_request_folder_access) with a one-line reason. If declined, ask the student to create an empty `step1_anki` folder in Documents and connect it with + → Add folder, then continue with that folder.
3. Copy every toolkit file and the `courses/` folder from the plugin's `toolkit/` into the new folder:
   - Cloud session linked to the computer: copy the toolkit into `/mnt/user-data/outputs/step1_anki/` with Bash, then write each file to `<Documents>/step1_anki/<same relative path>` with device_commit_files.
   - Session running on the student's own computer: copy with Bash directly.
4. On Mac, make the refresh shortcut executable: `chmod +x "Refresh Step 1 Export.command"` in the folder (through the computer shell).

## 3. Update an existing toolkit

If the folder's `Toolkit version` is missing (v1) or lower than the plugin's:
1. Say in one line what's being updated. Replace only the scripts, shortcuts and README (`*.py`, `*.command`, `*.bat`, `README.md`, the note inside `courses/`). Never overwrite `config.json`, the `courses/` files, `anki_step1_master.json` or `_manifest_step1.json`.
2. Merge settings: add any key that exists in the plugin's default `config.json` but is missing from theirs (including its `_help` comment key), keeping every existing value. Do it with a short python read-modify-write in place.
3. Create `courses/` if it doesn't exist, with the note file.

## 4. Connect the deck

From `info`:
- `NO_DECK` → walk them through: install Anki's AnkiConnect add-on (Tools → Add-ons → Get Add-ons → code `2055492159`, restart Anki), keep Anki open, then double-click "Refresh Step 1 Export" (Mac: the .command file — first time, right-click → Open → Open; Windows: the .bat file). Wait for them to say it's done, then rerun `info`.
- "No AnKing Step 1 notes found" from the refresh → the AnKing Step 1 deck (v12 tags) isn't in the open Anki profile.
- Export older than 7 days → suggest a refresh; carry on.

## 5. Settings

Ask, skipping anything already set unless the student wants to change it:
1. **Current block** (e.g. Cardio-Pulm, Renal, or Dedicated).
2. **Course material** (ask only if the step1-pro skill from the Pro add-on is available; otherwise skip and leave the default): use the course folder only when asked (`on_request`, default) or check it automatically for every entry and lecture request (`auto`).
3. **Own cards**: the tag prefix on cards they made themselves (or none).
4. **Retired cards**: the tag(s) they put on cards they've retired on purpose (or none).
5. **Yield tags**: their own high / mid / low yield tags, if any.
Write the answers into `config.json` in place with a short python read-modify-write. If they changed tag settings, they need to rerun the refresh for those to take effect; say so.

## 6. Course material (Pro add-on only)

Skip this step unless the step1-pro skill (step1-preclinical-pro) is available in this session.

If they set a current block, create `courses/<Block>/` and tell them to drop that block's slides, PDFs, notes and objectives in it (pptx, pdf, docx, txt, md; images and scanned PDFs work too). Mention that they can also just attach files to a message. If files are already there, run `python3 course_search.py list` and report how many lectures were found and any marked NEEDS_READ.

## 7. Test and finish

Run one test search through step1-core §4 steps 2 and 4 (for example `"MI|myocardial infarct" "troponin" "coagulative"`), and show the resulting Anki table so they can see their own cards. Finish with a short summary: toolkit version, deck export date and size, current block, course mode and course folders (Pro only), whether the Pro add-on is installed, and the one habit to keep (run the refresh about weekly with Anki open). Then list what they can type: /step1-explain, /step1-full, /step1-mechanism, /step1-compare, or just ask a question; with the Pro add-on also /step1-condition, /step1-drug, /step1-physiology, /step1-anatomy, /step1-molecular, /step1-lecture and /step1-pathway (list these only if Pro is installed).
