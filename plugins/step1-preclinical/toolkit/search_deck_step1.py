#!/usr/bin/env python3
"""
search_deck_step1.py  —  deterministic Anki lookup for the Step 1 / Preclerkship Claude project

Claude runs this on the linked computer. It never needs to read the deck into context.

  1) SEARCH (candidates for Claude to choose from)
     python3 search_deck_step1.py search "hemochromatosis" "HFE|C282Y" "hepcidin"
         options: --system Cardio,Renal   --resource sp,pa   --max 40   --min 2
                  --include-low   --include-retired

     Each argument is one concept. Use | for synonyms inside a concept ("MI|myocardial infarct").
     Terms match at word starts (so "embol" hits embolism/embolus); terms of 3 letters or
     fewer must match a whole word ("PE" will not hit "peptide").
     Low-yield cards are hidden unless --include-low. Retired cards (config.json
     "retire_tags") are hidden; the output says how many matched so Claude knows they exist.

     --system values: Cardio Pulm Renal GI Endo Repro MSK-Derm Neuro Psych HemeOnc Immuno
                      Micro Pharm Biochem Genetics Path Biostats-Ethics Embryo Anatomy
     --resource codes: fa uw nb pa sp sm sk bb bc px ph am

  2) TABLE (final, copy-paste block: Anki table + NID search string)
     python3 search_deck_step1.py table 1234567890123:H 2345678901234 3456789012345:L
         NID alone  -> default Relevance (see below)
         NID:H/M/L  -> Claude's override (🔴 HIGH / 🟠 MED / 🟡 LOW)
     Rows are re-sorted HIGH -> MED -> LOW, capped at 20, card text printed exactly as stored.
     Prints ONE nid: string covering every study card (suspended or not).

     Retire candidates go after --retire as NID="reason"; they get their own table
     (NID | Card Text | Retire Reasoning) and their own nid: string, and are removed from
     the study table:
     python3 search_deck_step1.py table 111:H 222 --retire 333="low yield: Step 2 management"

     Default relevance:
       🔴 HIGH  high yield AND linked to a UWorld/NBME question
       🟠 MED   high or mid yield, or linked to a question, or your own card
       🟡 LOW   everything else (low or untagged yield, Step 2-only cards)

  3) INFO
     python3 search_deck_step1.py info        (toolkit version, export date, counts, settings)

Every `search` also prints a Settings line (current_block and course_mode from config.json,
and which course folders exist) so Claude knows the student's block without another call.

Reads anki_step1_master.json in this folder (built by export_anki_step1.py).
"""

import datetime as dt
import errno
import json
import os
import re
import sys

VERSION = "2.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, "anki_step1_master.json")
MANIFEST = os.path.join(HERE, "_manifest_step1.json")
CONFIG = os.path.join(HERE, "config.json")
COURSES = os.path.join(HERE, "courses")
STALE_DAYS = 7
CELL_MAX = 200

YLD_RANK = {"high": 0, "mid": 1, "": 2, "low": 3}
LABEL = {"H": "🔴 HIGH", "M": "🟠 MED", "L": "🟡 LOW"}


# ─────────────────────────────── loading ─────────────────────────────────────

def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as e:
        if e.errno == errno.EDEADLK:          # macOS iCloud: file evicted to the cloud
            sys.exit("FILE_EVICTED: %s is stored in iCloud only.\n"
                     "Claude: stage this file with device_stage_files (that downloads it on the Mac), "
                     "then rerun this command." % path)
        raise


def load():
    if not os.path.exists(MASTER):
        sys.exit("NO_DECK: anki_step1_master.json is missing in %s.\n"
                 "Run 'Refresh Step 1 Export.command' on the Mac (Anki open) to build it." % HERE)
    return _read_json(MASTER)


def freshness():
    try:
        m = _read_json(MANIFEST)
        ts = dt.datetime.fromisoformat(m["exported_at"])
        age = (dt.datetime.now(ts.tzinfo) - ts).days
        line = "Deck export: %s (%d day%s old) · %s notes" % (
            ts.strftime("%Y-%m-%d"), age, "" if age == 1 else "s", format(m.get("notes", 0), ","))
        if age > STALE_DAYS:
            line += " · ⚠️ STALE — run the 'Refresh Step 1 Export' shortcut with Anki open"
        return line
    except Exception:
        return "Deck export date unknown (no _manifest_step1.json)."


def settings_line():
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            c = json.load(fh)
    except Exception:
        c = {}
    blocks = []
    if os.path.isdir(COURSES):
        blocks = sorted(d for d in os.listdir(COURSES)
                        if os.path.isdir(os.path.join(COURSES, d)) and not d.startswith((".", "_")))
    return "Settings: current_block = %s · course_mode = %s · course folders: %s · toolkit v%s" % (
        (c.get("current_block") or "").strip() or "(none)",
        (c.get("course_mode") or "on_request").strip(),
        ", ".join(blocks) if blocks else "(none)", VERSION)


# ─────────────────────────────── helpers ─────────────────────────────────────

def one_line(s, limit=CELL_MAX):
    s = re.sub(r"\s+", " ", s or "").replace("|", "/").replace("{{", "").replace("}}", "").strip()
    return s if len(s) <= limit else s[:limit].rstrip() + "…"


def default_label(r):
    s, y, q = r.get("s", ""), r.get("y", ""), r.get("q", 0)
    if s == "s2":
        return "L"
    if y == "high" and q:
        return "H"
    if y in ("high", "mid") or q or s == "pp":
        return "M"
    return "L"


def status(r):
    if r.get("rt"):
        return "🗑 retired"
    st = {"susp": "⏸ suspended", "new": "new", "active": "active"}.get(r.get("st"), "—")
    extra = []
    if r.get("lp"):
        extra.append("3+ lapses")
    if r.get("mq"):
        extra.append("missed-Q")
    if r.get("fl"):
        extra.append("flagged")
    return st + ("" if not extra else " · " + " · ".join(extra))


def compile_group(arg):
    pats = []
    for term in [t.strip() for t in arg.split("|") if t.strip()]:
        esc = re.escape(term).replace(r"\ ", r"\s+")
        pats.append(r"\b%s\b" % esc if len(term) <= 3 else r"\b%s" % esc)
    return re.compile("|".join(pats), re.I)


def csv_set(v):
    return {s.strip().lower() for s in v.split(",") if s.strip()}


# ─────────────────────────────── commands ────────────────────────────────────

def cmd_search(argv):
    systems, resources, maxn, minhits = None, None, 40, None
    include_low, include_retired, groups = False, False, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--system", "--shelf"):
            systems = csv_set(argv[i + 1]); i += 2; continue
        if a == "--resource":
            resources = csv_set(argv[i + 1]); i += 2; continue
        if a == "--max":
            maxn = int(argv[i + 1]); i += 2; continue
        if a == "--min":
            minhits = int(argv[i + 1]); i += 2; continue
        if a == "--include-retired":
            include_retired = True; i += 1; continue
        if a == "--include-low":
            include_low = True; i += 1; continue
        groups.append(a); i += 1
    if not groups:
        sys.exit("usage: search_deck_step1.py search \"concept\" \"synonym1|synonym2\" ...")
    if minhits is None:
        minhits = len(groups) if len(groups) <= 2 else max(2, (len(groups) + 1) // 2)

    recs = load()
    pats = [compile_group(g) for g in groups]
    hits, retired_hidden, low_hidden = [], [], 0
    for r in recs:
        if systems and not any(s.lower().startswith(tuple(systems)) for s in r.get("sy", [])):
            continue
        if resources and not ({x.lower() for x in r.get("r", [])} & resources):
            continue
        t, x = r.get("t", ""), r.get("x", "")
        in_t = sum(1 for p in pats if p.search(t))
        in_x = sum(1 for p in pats if not p.search(t) and x and p.search(x))
        if in_t + in_x < minhits:
            continue
        if r.get("rt") and not include_retired:
            retired_hidden.append(r["n"])
            continue
        if not include_low and r.get("y") == "low":
            low_hidden += 1
            continue
        key = (-(in_t * 3 + in_x), "HML".index(default_label(r)), YLD_RANK.get(r.get("y"), 2),
               -r.get("q", 0), r.get("st") == "susp", -r.get("mq", 0), -r.get("lp", 0))
        hits.append((key, in_t, in_x, r))
    hits.sort(key=lambda h: h[0])

    print(freshness())
    print(settings_line())
    print("Keywords searched: %s  (min concepts matched: %d)" % (" · ".join(groups), minhits))
    print("Matches: %d%s" % (len(hits), "" if len(hits) <= maxn else " — showing top %d" % maxn))
    if low_hidden:
        print("Low-yield matches hidden: %d — rerun with --include-low to view" % low_hidden)
    if retired_hidden:
        print("Retired matches hidden: %d (%s) — rerun with --include-retired to view; never for study"
              % (len(retired_hidden), " OR ".join("nid:" + n for n in retired_hidden[:10])))
    print()
    if not hits:
        print("NO_MATCHES — broaden with synonyms (term1|term2) or lower --min.")
        return
    print("| # | NID | Card Text | Src | Yield | Qs | Systems | Status | Hit |")
    print("|---|-----|-----------|-----|-------|----|---------|--------|-----|")
    for k, (_, in_t, in_x, r) in enumerate(hits[:maxn], 1):
        print("| %d | %s | %s | %s | %s | %s | %s | %s | %d+%d |" % (
            k, r["n"], one_line(r["t"], 160), r.get("s", ""), r.get("y", "") or "—",
            r.get("q", 0) or "—", ",".join(r.get("sy", [])) or "—", status(r), in_t, in_x))
    print("\nSrc: s1 AnKing Step 1 · pp your own card · s2 Step 2-only. "
          "Qs = linked UWorld/NBME questions. Hit = concepts matched in card text + in Extra only.")
    print("Next: python3 search_deck_step1.py table NID[:H|M|L] ... [--retire NID=\"reason\"]")


def cmd_table(argv):
    if not argv:
        sys.exit('usage: search_deck_step1.py table NID[:H|M|L] ... [--retire NID="reason" ...]')
    recs = load()
    by_id = {r["n"]: r for r in recs}
    study_args, retire_args = argv, []
    if "--retire" in argv:
        k = argv.index("--retire")
        study_args, retire_args = argv[:k], argv[k + 1:]

    # retire candidates first, so a card can't land in both tables
    cands, missing, retired, seen = [], [], [], set()
    for a in retire_args:
        nid, _, reason = a.partition("=")
        nid, reason = nid.strip(), reason.strip()
        r = by_id.get(nid)
        if not r:
            missing.append(nid); continue
        if r.get("rt"):
            retired.append(nid); continue           # already retired, nothing to do
        if nid in seen:
            continue
        seen.add(nid)
        cands.append((r, reason or "—"))

    rows = []
    for order, a in enumerate(study_args):
        nid, _, lab = a.partition(":")
        nid = nid.strip()
        r = by_id.get(nid)
        if not r:
            missing.append(nid); continue
        if r.get("rt"):
            retired.append(nid); continue
        if nid in seen:
            continue                                # duplicate or a retire candidate
        seen.add(nid)
        lab = lab.strip().upper()[:1] or default_label(r)
        if lab not in LABEL:
            lab = default_label(r)
        rows.append(("HML".index(lab), order, lab, r))
    rows.sort(key=lambda x: (x[0], x[1]))
    dropped = rows[20:]
    rows = rows[:20]

    if missing:
        print("⚠️ NOT IN DECK (omitted — never fabricate): %s\n" % ", ".join(missing))
    if retired:
        print("🗑 ALREADY RETIRED (omitted): %s\n" % ", ".join(retired))

    if rows:
        print("| NID | Card Text | Relevance | Status |")
        print("|-----|-----------|-----------|--------|")
        for _, _, lab, r in rows:
            print("| %s | %s | %s | %s |" % (r["n"], one_line(r["t"]), LABEL[lab], status(r)))
        print()
        print(" OR ".join("nid:" + r["n"] for _, _, _, r in rows))
        if dropped:
            print("\n(%d lower-ranked cards dropped — 20-card cap)" % len(dropped))
    else:
        print("No matching study cards found.")

    if cands:
        print("\n**🗑 Retire candidates**\n")
        print("| NID | Card Text | Retire Reasoning |")
        print("|-----|-----------|------------------|")
        for r, reason in cands[:20]:
            print("| %s | %s | %s |" % (r["n"], one_line(r["t"]), one_line(reason, 160)))
        print()
        print(" OR ".join("nid:" + r["n"] for r, _ in cands[:20]))

    print("\n" + freshness())


def cmd_info():
    load()
    print("Toolkit version: %s" % VERSION)
    print(freshness())
    print(settings_line())
    if os.path.exists(MANIFEST):
        m = _read_json(MANIFEST)
        for k in ("by_source", "by_yield", "by_state", "by_system", "no_system_tag",
                  "question_linked", "retired"):
            print("%s: %s" % (k, m.get(k)))
        if not m.get("retire_tags_configured"):
            print("retire_tags: none set in config.json (no cards are treated as retired)")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("search", "table", "info"):
        print(__doc__)
        sys.exit(1)
    {"search": lambda: cmd_search(sys.argv[2:]),
     "table": lambda: cmd_table(sys.argv[2:]),
     "info": cmd_info}[sys.argv[1]]()


if __name__ == "__main__":
    main()
