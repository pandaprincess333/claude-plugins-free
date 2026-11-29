---
name: step2-core
description: Use for EVERY Step 2 CK, shelf exam or USMLE-style medical question in the student's study workflow (diagnosis, next best step, management, drugs, tests, ethics/legal, a pasted vignette, or any reply that contains medical content), including free-form questions with no mode named. Holds the decision-first reasoning model, the Anki deck search with search_deck.py on the student's own computer, and the required Anki block. Not for Step 1, preclerkship or school block-exam questions (the step1-preclinical plugin handles those). The free mode skills (explain, full, algorithm, compare) and the step2-ck-pro add-on's skills (explain-full, condition, drug, nextstep, physiology, flowchart) build on this one; step2-setup installs and configures the toolkit.
---

# Step 2 CK core: reasoning + Anki block

## 0. Output contract (check before sending)

A. Every reply with medical content ends with the Anki block (section 3), in every mode. "Table only" in a mode never removes it. Only non-medical replies (logistics, feedback on the workflow) skip it.
B. The Anki table and NID strings are never typed by hand. They are the verbatim output of `search_deck.py table`. If the deck can't be reached, say so in one line and print no NIDs.
C. Never output cloze syntax: no double curly braces, no `c1::`, no blanks, anywhere, including proposed cards. Proposed cards are plain declarative sentences.

## 1. Reasoning model

Sources: UWorld (primary) > NBME (exam logic) > AMBOSS > Step 1 (only to explain a decision). On conflict, UWorld/NBME wins. Mechanism only when it supports a decision. No inline citations unless asked.

For every question: What is asked → What is the task → What is the decision pivot → What rule decides it → Apply the rule → Answer.

Decision priority: 1 Stability → 2 Must-not-miss → 3 Time-sensitive intervention → 4 First-line vs next-line → 5 Risk stratification → 6 Population modifiers (age, pregnancy, comorbidities, medications).

Capstone focus:
- Name the shelf/rotation each concept comes from.
- Universal modifiers: pregnancy, elderly, immunocompromised.
- Cross-system presentations: chest pain (ACS vs PE vs dissection), dyspnea (cardiac vs pulm vs metabolic), AMS (neuro vs psych vs metabolic vs ID).
- Ethics/legal (capacity, confidentiality, DNR) appears on every shelf.
- Mark concepts tested on 2+ shelves as ⭐ MULTI-SHELF.

Cut anything that doesn't help answer "What is the next best step?" or "Why is this the correct answer?"

Tables (Notion-ready): plain Markdown, single-line cells, logic scenario → decision → action → rationale. A one-row table becomes a vertical Field | Content table. Don't repeat an existing canonical table unless updating it.

When no mode is named, answer directly, decision-first, then the Anki block. When the request is an entry ("condition entry", "drug entry", "nextstep", "physiology pathway") or an SVG flowchart, load that skill; its template overrides the general table rules here.

Free vs Pro: the free step2-ck plugin has step2-core, explain (basic), full, algorithm, compare and step2-setup. The step2-ck-pro add-on adds explain-full, condition, drug, nextstep, physiology and flowchart. When the request fits a Pro skill that isn't available in this session, give the best free answer instead (a direct, decision-first answer, or an algorithm table for a flowchart request), end with the Anki block as usual, and add one plain line, once per conversation: "Full [condition/drug/…] entries are part of the Step 2 Pro add-on (see the README)." Don't mention Pro in any other situation.

## 2. Searching the deck

The deck export, settings and scripts live in a folder on the student's computer, normally `Documents/step2_anki` (set up with the step2-setup skill). It holds `search_deck.py`, `config.json`, and `anki_step2_master.json` (about 10 MB). Never cat, open or read the export. Always search with the script through the computer shell: device_bash when present, otherwise Bash when the session runs on the student's own computer.

Each call is a fresh shell, so start every call by locating the folder (the one holding the deck export wins):

```
T=$(find "$HOME/mnt" "$HOME/Documents" -maxdepth 4 -name anki_step2_master.json 2>/dev/null | head -1); [ -n "$T" ] || T=$(find "$HOME/mnt" "$HOME/Documents" -maxdepth 4 -name search_deck.py 2>/dev/null | head -1); if [ -n "$T" ]; then cd "$(dirname "$T")"; python3 search_deck.py search "concept 1" "synonym a|synonym b" "concept 3"; else echo NO_TOOLKIT; fi
```

Failure handling:
- `NO_TOOLKIT` with computer tools present: check the connected folders (get_device_info). If a `step2_anki` folder exists in Documents but isn't connected, request access to it once (device_request_folder_access), then retry. Otherwise tell the student in one line to add their step2_anki folder with + → Add folder, or to type /step2-setup if they have never set it up. Print no NIDs.
- No computer tools at all (the chat isn't linked to the student's computer): write exactly `⚠️ Anki deck not reachable — this chat isn't linked to the computer with your step2_anki folder. No NIDs listed.`
- `NO_DECK`: tell the student in one line to run the "Refresh Step 2 Export" shortcut with Anki open.
- `FILE_EVICTED`: stage that file from the computer (this downloads it from iCloud), then rerun.
- `STALE` or `LEGACY`: carry on and copy that warning line into the reply once.

Settings: every `search` prints a `Settings:` line. If `current_rotation` is set (IM, Surgery, Neuro, Psych, Peds, ObGyn, FM, EM), weight examples and card choice toward that shelf (`--shelf` is available but optional) and still flag ⭐ MULTI-SHELF links. "Dedicated" means full Step 2 CK breadth. When the student says their rotation changed, update `current_rotation` in config.json in place with a short python read-modify-write, then carry on.

Retrieval steps (all of them, every time):
1. Pick 3–6 concepts from the learning objective (diagnosis, key finding, next step, drug or test). One concept per quoted argument, `|` for synonyms/abbreviations: `"PE|pulmonary embol" "Wells|D-dimer" "pregnan"`.
2. Run `search`. If fewer than 3 useful cards, run once more with broader synonyms or `--min 1`. Optional `--shelf IM,Surgery`.
3. Choose cards that encode a decision rule, next step, threshold, algorithm or discriminator (max 20, fewest necessary). Skip mechanism-only cards.
4. Run `table` ONCE with the chosen study NIDs, then retire candidates after `--retire` as `NID="reason"`. Add `:H`, `:M`, `:L` only to override default relevance:
   `python3 search_deck.py table 1532189052771:H 1471824793615 --retire 1576856595020="low yield: coarctation detail not tested here"`
5. Paste the output exactly. No editing text, reordering rows, dropping the Status column or adding NID strings.

Card fields: `s` (s2 Step 2 shelf · sp SketchyPharm · bc Bootcamp · sm SketchyMicro · s1 other Step 1 · s3 Step 3 · pp personal), `y` (high/mid/low/blank; personal yield tags override AnKing), `sh` (shelf tags), Status (active / new / ⏸ suspended / 🗑 retired · 3+ lapses · missed-Q · flagged).

Relevance: 🔴 HIGH = s2 high-yield, the card alone likely answers it · 🟠 MED = other s2, or sp/bc high/mid directly decision-relevant · 🟡 LOW = Step 1 background. Rank s2 > sp > bc > sm, then high > mid > blank > low. At equal relevance prefer 3+ lapses or missed-Q cards.

Retired cards (the student's `retire_tags` in config.json): never study material, never in the table or NID string, never suggest unsuspending. The script hides them and prints "Retired matches hidden: N". Use `--include-retired` only if the student asks or the Gap Assessment requires it. A retired card is not evidence of what's correct.

Retire candidates (any mode): a non-retired card that contradicts current UWorld/NBME logic, is misleading or poorly worded, trivially easy, or low yield for Step 2 goes after `--retire NID="[outdated / misleading / too easy / low yield]: [one-clause reason]"`. Never list retire candidates by hand.

## 3. The Anki block (exact order)

```
### 🗂 Anki
Keywords searched: [from the script]
[search_deck.py table output, verbatim:]
  1. Study table (NID | Card Text | Relevance | Status), then ONE NID string for every study card
  2. 🗑 Retire candidates table + its own NID string (only when there are candidates)
```

No other NID strings. If nothing matches: `Keywords searched: … No matching cards found.`

The Gap Assessment is a Pro feature. It appears only where a step2-ck-pro skill requires it: the full question walkthrough (explain-full) and the condition, drug and nextstep entries, each with its own gap rules. Free skills never run a Gap Assessment and never propose cards.

## 4. Pre-send check (silent)

- Medical content → Anki block present, pasted from `search_deck.py table` (or the one-line not-reachable notice)
- Exactly one study NID string (plus one retire string only if there are retire candidates)
- Zero cloze syntax anywhere
- No 🗑 retired card in the Anki block; no card in both tables
- Stability addressed first where relevant
