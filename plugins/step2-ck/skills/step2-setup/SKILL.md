---
name: step2-setup
description: First-time setup and maintenance for the step2-ck workflow. Use when the student types /step2-setup, says they are new to the Step 2 plugin, asks to set up, check, update or repair their step2_anki toolkit, connect their Anki deck for Step 2, or change their Step 2 settings (current rotation/shelf, personal, retire or yield tags). Installs or updates the toolkit scripts on their computer, fills in config.json with them and runs a test search.
---

# Step 2 setup and maintenance

This is a logistics workflow: no Anki block. Speak plainly; don't show file paths or commands unless the student asks. Ask with AskUserQuestion when it's available, otherwise in plain text, one short question at a time.

The plugin carries the current toolkit in its `toolkit/` folder, two levels up from this skill's base directory (`<skill base>/../../toolkit/`): `search_deck.py`, `export_anki_step2.py`, `config.json` (defaults), `README.md`, `Refresh Step 2 Export.command`, `Refresh Step 2 Export (Windows).bat`. Read the plugin's toolkit version from the `VERSION = "…"` line in its `search_deck.py`.

Run commands on the student's computer as step2-core §2 describes (device_bash when present, otherwise Bash on their own computer).

## 1. Find the toolkit folder

Run the step2-core §2 locator with `info` instead of `search`.
- Found → note its `Toolkit version` (missing = pre-1.0), export date and Settings line, then go to step 3.
- `NO_TOOLKIT` and no computer tools at all → tell the student this chat has to be opened in the Claude desktop app on the computer where Anki lives, then stop.
- `NO_TOOLKIT` with computer tools → step 2.

## 2. Install the toolkit (new students)

1. Ask where to put it; default: a new folder `step2_anki` in Documents. If an existing step2_anki folder is somewhere else, ask them to connect it with + → Add folder instead and go back to step 1.
2. Get access: request access to the Documents folder (device_request_folder_access) with a one-line reason. If declined, ask the student to create an empty `step2_anki` folder in Documents and connect it with + → Add folder, then continue with that folder.
3. Copy every toolkit file from the plugin's `toolkit/` into the new folder:
   - Cloud session linked to the computer: copy the toolkit into `/mnt/user-data/outputs/step2_anki/` with Bash, then write each file to `<Documents>/step2_anki/<same file name>` with device_commit_files.
   - Session running on the student's own computer: copy with Bash directly.
4. On Mac, make the refresh shortcut executable: `chmod +x "Refresh Step 2 Export.command"` in the folder (through the computer shell).

## 3. Update an existing toolkit

If the folder's `Toolkit version` is missing or lower than the plugin's:
1. Say in one line what's being updated.
2. Custom exporter check: if the folder contains an export script that isn't `export_anki_step2.py` (for example `export_anki_step2_v6.py`), or `_manifest.json` names another exporter, the student has their own refresh. Then replace ONLY `search_deck.py`, add `config.json` if missing, and tell them their own refresh shortcut stays in use. Don't add the toolkit's refresh shortcuts or export script.
3. Otherwise replace the scripts, shortcuts and README (`*.py` from the toolkit, `*.command`, `*.bat`, `README.md`).
4. Never overwrite `config.json`, `anki_step2_master.json`, `_manifest.json` or any file the toolkit doesn't ship.
5. Merge settings: add any key that exists in the plugin's default `config.json` but is missing from theirs (including its `_help` comment key), keeping every existing value. Do it with a short python read-modify-write in place.

## 4. Connect the deck

From `info`:
- `NO_DECK` → walk them through: install Anki's AnkiConnect add-on (Tools → Add-ons → Get Add-ons → code `2055492159`, restart Anki), keep Anki open, then double-click "Refresh Step 2 Export" (Mac: the .command file — first time, right-click → Open → Open; Windows: the .bat file). Wait for them to say it's done, then rerun `info`.
- "No AnKing Step 2 notes found" from the refresh → the AnKing deck with v12 Step 2 tags isn't in the open Anki profile.
- Export older than 7 days → suggest a refresh; carry on.

## 5. Settings

Ask, skipping anything already set unless the student wants to change it:
1. **Current rotation / shelf**: IM, Surgery, Neuro, Psych, Peds, ObGyn, FM, EM, or Dedicated.
2. **Own cards**: the tag prefix on cards they made themselves (or none).
3. **Retired cards**: the tag(s) they put on cards they've retired on purpose (or none).
4. **Yield tags**: their own high / mid / low yield tags, if any.
5. **Step 1 foundations**: keep AnKing Step 1 cards (SketchyPharm, Bootcamp) in the export as background (default yes).
Write the answers into `config.json` in place with a short python read-modify-write. If they changed tag or include settings and use the toolkit's refresh, they need to rerun the refresh for those to take effect; say so. (Students with their own exporter from step 3.2 keep their exporter's tag rules; config.json then only drives the rotation setting.)

## 6. Test and finish

Run one test search through step2-core §2 retrieval steps 2 and 4 (for example `"PE|pulmonary embol" "pregnan" "CT|V/Q"`), and show the resulting Anki table so they can see their own cards. Finish with a short summary: toolkit version, deck export date and size, current rotation, and the one habit to keep (run the refresh about weekly with Anki open). Then list what they can type: /explain (or paste a question or screenshot), /full, /algorithm, /compare, or just ask a question; with the Pro add-on (step2-ck-pro) also /condition, /drug, /nextstep, /physiology and /flowchart (list these only if Pro is installed). Mention in the summary whether the Pro add-on is installed.
