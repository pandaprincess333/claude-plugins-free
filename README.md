# Boards Anki Workflow for Claude

Free study workflows for **USMLE Step 1 / preclerkship** and **Step 2 CK / shelf exams**, built as Claude plugins. Claude answers questions the way UWorld and NBME test them, and ends every medical answer with a table of the matching cards from **your own** AnKing deck, ready to unsuspend.

Claude never uploads your deck. Small scripts search an export of it on your own computer and read only the matching cards.

## What's free and what's Pro

| Feature | Free | Pro |
|---|---|---|
| Deck search + Anki block on every answer (your own cards, relevance, status, retire candidates) | ✅ | ✅ |
| Free-form questions, mechanism-first (Step 1) or decision-first (Step 2) | ✅ | ✅ |
| Question walkthrough | Basic: task, hop chain / decision pivot, answer, objective | Full: answer-key check, answer-choice table with trap types, Gap Assessment with proposed cards |
| Quick modes: `/step1-full`, `/step1-mechanism`, `/step1-compare` · `/full`, `/algorithm`, `/compare` | ✅ | ✅ |
| Setup command and automatic reply check | ✅ | ✅ |
| Entry templates: Step 1 condition, drug, physiology, anatomy, molecular · Step 2 condition, drug, nextstep, physiology | | ✅ |
| Gap Assessment and proposed new cards | | ✅ |
| Course material: your lecture slides and `/step1-lecture` (Step 1) | | ✅ |
| SVG flowchart cards for Anki (`/step1-pathway`, `/flowchart`) | | ✅ |

**Get Pro:** [Patreon — link here](https://www.patreon.com/YOUR-PAGE). Subscribers get the Pro add-on files and every update.

## What you need

- The **Claude desktop app** (Mac or Windows) on a paid Claude plan
- **Anki** with the **AnKing deck (v12)** and the **AnkiConnect** add-on (code `2055492159`)
- **Python 3**

## Install

**Claude desktop app:** download the `.plugin` file for your exam from this repository's **Releases** page, then install it on the **Plugins** page in Claude. In a new chat, type `/step1-setup` or `/step2-setup`.

**Claude Code:** add this repository as a marketplace, then install:
```
/plugin marketplace add YOUR-GITHUB-USERNAME/boards-anki-workflow
/plugin install step1-preclinical@boards-anki-workflow
/plugin install step2-ck@boards-anki-workflow
```

Step-by-step setup and usage guides for both workflows are in [`docs/`](docs/).

## Repository layout

| Path | What it is |
|---|---|
| `plugins/step1-preclinical/` | Step 1 free core plugin (skills, hook, toolkit scripts) |
| `plugins/step2-ck/` | Step 2 free core plugin |
| `.claude-plugin/marketplace.json` | Marketplace catalog for Claude Code |
| `docs/` | Setup & usage guides (PDF) |
| `scripts/build.sh` | Packages each plugin into `dist/<name>-<version>.plugin` |

## Contributing

Issues and pull requests are welcome for the free cores: bug reports, better search synonyms, clearer instructions. Please don't include anyone's deck export, review data, question-bank text or faculty slides.

## License

Code (scripts, hooks) is MIT. Instructions, templates and docs are CC BY-NC-SA 4.0: free to use and adapt, not to sell. See [LICENSE](LICENSE).

## Disclaimer

A study aid, not medical advice. Answers can be wrong; check them against your question bank, references and faculty. Not affiliated with or endorsed by Anthropic, AnKing/AnkiHub, UWorld, NBME, AMBOSS, First Aid or any school.
