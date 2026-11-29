# Boards Anki Workflow for Claude

![Step 1](https://img.shields.io/badge/USMLE-Step%201-blue)
![Step 2](https://img.shields.io/badge/USMLE-Step%202%20CK-green)
![Platform](https://img.shields.io/badge/Platform-Claude-orange)
![Free Edition](https://img.shields.io/badge/Lite-Free-brightgreen)
[![Patreon](https://img.shields.io/badge/Patreon-Get%20Pro-FF424D?logo=patreon)](https://www.patreon.com/PandaPrincess333)

**AI-powered medical study workflows built for medical students.**

Designed for **USMLE Step 1, Step 2 CK, preclinical block exams, and clinical shelf exams**.

Boards Anki Workflow combines structured medical explanations, board-style reasoning, and personalized flashcard recommendations from **your own AnKing deck**, ready to unsuspend.

---

## 📥 Free Downloads

Both Lite editions are permanently free. No trial period, payment, or Patreon membership required.

| | Step 1 Lite | Step 2 Lite |
|---|---|---|
| **Designed for** | Step 1 & preclinical coursework | Step 2 CK & clinical clerkships |
| **Approach** | Mechanism-first reasoning | Decision-first reasoning |
| **Question walkthroughs** | ✅ | ✅ |
| **AnKing integration** | ✅ | ✅ |
| **Price** | Free | Free |
| **Download** | [Step 1 Lite](https://github.com/pandaprincess333/claude-plugins-free/releases) | [Step 2 Lite](https://github.com/pandaprincess333/claude-plugins-free/releases) |

[![Download](https://img.shields.io/badge/Download-Free%20Plugins-blue?style=for-the-badge&logo=github)](https://github.com/pandaprincess333/claude-plugins-free/releases)

📖 [Installation and usage guides](docs/)

> **New here?** Download the `.plugin` file for your exam and follow the corresponding setup guide. You do not need to download the repository's source code or build scripts.

---

## ⭐ Upgrade to Pro

Unlock advanced medical study workflows, comprehensive entry templates, personalized Gap Assessments, and additional study tools.

| Step 1 Pro | Step 2 Pro | Pro Bundle |
|---|---|---|
| Complete preclinical workflow | Complete clinical workflow | Both complete workflows |
| All Step 1 advanced features | All Step 2 advanced features | All advanced features |
| Step 1 updates | Step 2 updates | Updates for both plugins |
| [Get Step 1 Pro](https://www.patreon.com/PandaPrincess333) | [Get Step 2 Pro](https://www.patreon.com/PandaPrincess333) | [Get Both & Save](https://www.patreon.com/PandaPrincess333) |

Purchase only the workflow you need, or unlock both at a discounted bundle price.

[![Get Pro](https://img.shields.io/badge/Unlock-Pro%20Edition-FF424D?style=for-the-badge&logo=patreon)](https://www.patreon.com/PandaPrincess333)

---

## Free vs. Pro

| Feature | Lite | Pro |
|---|:---:|:---:|
| Personalized AnKing deck search | ✅ | ✅ |
| Relevant Anki card IDs ready to unsuspend | ✅ | ✅ |
| Card relevance and review status | ✅ | ✅ |
| Retire candidates | ✅ | ✅ |
| Free-form medical questions | ✅ | ✅ |
| Mechanism-first Step 1 explanations | ✅ | ✅ |
| Decision-first Step 2 explanations | ✅ | ✅ |
| Basic practice question walkthroughs | ✅ | ✅ |
| Quick study modes | ✅ | ✅ |
| Guided setup command | ✅ | ✅ |
| Automatic reply checks | ✅ | ✅ |
| Advanced practice question walkthroughs | — | ✅ |
| Answer-key verification | — | ✅ |
| Answer-choice analysis and trap identification | — | ✅ |
| Comprehensive condition entries | — | ✅ |
| Comprehensive pharmacology entries | — | ✅ |
| Physiology entries | — | ✅ |
| Anatomy and molecular science entries (Step 1) | — | ✅ |
| Next-best-step management entries (Step 2) | — | ✅ |
| Personalized Gap Assessments | — | ✅ |
| Proposed new Anki cards | — | ✅ |
| Lecture and course material integration (Step 1) | — | ✅ |
| Anki-ready SVG flowcharts | — | ✅ |

### What makes Boards Anki Workflow different?

Unlike general-purpose AI study tools, Boards Anki Workflow is designed around how medical concepts are tested on board examinations.

Every medical answer is designed to connect the explanation with relevant flashcards from your existing AnKing collection.

Spend less time manually searching for cards and more time understanding and reviewing the material.

---

## 🚀 Getting Started

### System Requirements

- **Claude Desktop** for macOS or Windows
- A compatible **paid Claude plan** with custom plugin support
- **Anki Desktop**
- **AnKing v12**
- **AnkiConnect** add-on (code `2055492159`)
- **Python 3**

> [!IMPORTANT]
> University and organization-managed Claude accounts may restrict custom plugin installation. Verify that your Claude account supports plugins before purchasing a Pro membership.

### Installation

**1. Download your plugin**

Visit the [Releases page](https://github.com/pandaprincess333/claude-plugins-free/releases) and download the `.plugin` file corresponding to your exam.

**2. Prepare Anki**

Install AnkiConnect through:

`Tools → Add-ons → Get Add-ons`

Enter the following add-on code:

```
2055492159
```

Restart Anki.

**3. Install the Claude plugin**

Open Claude Desktop and navigate to the Plugins management area. Upload the downloaded `.plugin` file.

**4. Configure your Claude Project**

Follow the provided setup guide and paste the included project instructions into your Claude Project.

**5. Run the setup command**

For Step 1:

```
/step1-setup
```

For Step 2:

```
/step2-setup
```

Follow Claude's setup prompts, then start studying.

📖 See the [complete setup and usage guides](docs/) for detailed instructions and troubleshooting.

---

## 📚 Available Study Modes

### Step 1 Lite

| Command | Function |
|---|---|
| `/step1-setup` | Configure your study environment |
| `/step1-full` | Full topic explanation |
| `/step1-mechanism` | Mechanism-focused explanation |
| `/step1-compare` | Side-by-side comparison |

### Step 2 Lite

| Command | Function |
|---|---|
| `/step2-setup` | Configure your study environment |
| `/full` | Full clinical explanation |
| `/algorithm` | Clinical decision-making algorithm |
| `/compare` | Side-by-side clinical comparison |

You can also ask questions naturally without using commands.

### Additional Step 1 Pro Features

- Advanced question walkthroughs
- Answer-key verification
- Comprehensive condition entries
- Pharmacology entries
- Physiology entries
- Anatomy entries
- Molecular science entries
- Lecture and course material analysis
- Anki-ready pathway diagrams
- Personalized Gap Assessments
- Proposed new flashcards

### Additional Step 2 Pro Features

- Advanced clinical question walkthroughs
- Answer-key verification
- Comprehensive condition entries
- Pharmacology entries
- Next-best-step management entries
- Clinical physiology entries
- Clinical flowcharts
- Personalized Gap Assessments
- Proposed new flashcards

---

## 🔒 Privacy

Your Anki deck is searched using local scripts and a local deck export.

The workflow is designed to retrieve relevant cards rather than upload your entire Anki collection. Selected card content may be processed by Claude to generate your study response.

Do not share personal deck exports, review history, confidential course materials, or identifiable patient information.

---

## ☕ Support Development

Boards Anki Workflow is independently developed to make medical studying more efficient and accessible.

If you find these free tools useful, consider supporting development through Patreon.

Your support helps maintain the free editions and develop additional medical study tools.

[![Patreon](https://img.shields.io/badge/Support%20on-Patreon-FF424D?style=for-the-badge&logo=patreon)](https://www.patreon.com/PandaPrincess333)

---

## 🛠️ Developer Documentation

<details>
<summary><strong>Claude Code Installation</strong></summary>

Add the repository as a marketplace:

```bash
/plugin marketplace add pandaprincess333/claude-plugins-free
```

Install Step 1:

```bash
/plugin install step1-preclinical@boards-anki-workflow
```

Install Step 2:

```bash
/plugin install step2-ck@boards-anki-workflow
```

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

These files are intended for developers and advanced users. Ordinary users do not need to interact with them.

| Path | Purpose |
|---|---|
| `plugins/step1-preclinical/` | Step 1 Lite source files |
| `plugins/step2-ck/` | Step 2 Lite source files |
| `docs/` | Setup and usage guides |
| `dist/` | Finished installable plugin packages |
| `scripts/build.sh` | Developer packaging script |
| `.claude-plugin/` | Claude marketplace configuration |
| `.github/` | GitHub configuration |
| `README.md` | Product overview |
| `LICENSE` | Licensing and usage terms |

</details>

<details>
<summary><strong>Building from Source</strong></summary>

Run the included build script from the repository root:

```bash
bash scripts/build.sh
```

The script generates versioned `.plugin` packages in the `dist/` folder.

This step is not required for ordinary installation.

</details>

<details>
<summary><strong>Contributing</strong></summary>

Issues and pull requests are welcome for the free editions, including:

- Bug reports
- Improved search synonyms
- Clearer documentation
- Compatibility improvements

Please do not include personal deck exports, review data, copyrighted question-bank content, or faculty slides.

</details>

---

## License

- **Code, scripts, and hooks:** MIT License
- **Instructions, templates, and documentation:** CC BY-NC-SA 4.0

See [LICENSE](LICENSE) for complete licensing terms.

The Pro editions are distributed separately under their respective proprietary license terms.

---

## Disclaimer

Boards Anki Workflow is an educational study aid, not medical advice.

AI-generated answers may contain errors. Always verify information against authoritative medical references, question banks, and faculty instruction.

Independently developed. Not affiliated with or endorsed by Anthropic, AnKing, AnkiHub, UWorld, NBME, AMBOSS, First Aid, USMLE, or any medical school.