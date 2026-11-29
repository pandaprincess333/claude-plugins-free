---
name: step1-full
description: "STEP1-FULL mode. Use when the student types /step1-full or says STEP1-FULL for a topic, concept or vignette and wants the full worked reasoning: stem decoding, hop chain, mechanism and a summary table, followed by the Anki block. For a structured condition, drug, physiology, anatomy or molecular entry, use that entry skill instead."
---

# STEP1-FULL

Input = the topic, concept or vignette the student gives. If there is none, ask for it in one line and stop.
Follow the step1-core skill (load it first if it isn't loaded). Course material follows step1-core §3. Never use cloze syntax.

Output, in this order:
1. **Stem decoding** (for a vignette) or **Concept frame** (for a topic): the key findings or facts, and what each one points to. Table: Finding | Points to | Why.
2. **Hop chain**: findings → diagnosis or process → asked attribute, written as arrows, with each hop named (for a topic: the 2–3 hops a question would most likely build on it).
3. **Mechanism**: the chain that explains every key finding, as a mechanism-chain table (Step | Event | Consequence), using ↑ ↓ →.
4. **Summary table**: the canonical Notion-ready table for this topic (step1-core §7 types), with discriminators bolded.
5. **Yield** line: High / Medium / Low · System · Discipline (⭐ MULTI-SYSTEM if 2+), plus a one-line clinical bridge only if it helps recall.
6. **Course vs board** line(s), only if course material is in scope and conflicts.
7. The Anki block (step1-core §5). No Gap Assessment unless the input is a practice question stem, in which case use step1-explain instead.
