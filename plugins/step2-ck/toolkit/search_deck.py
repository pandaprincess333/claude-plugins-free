#!/usr/bin/env python3
"""
search_deck.py  —  deterministic Anki lookup for the step2-ck Claude workflow

Claude runs this on the student's computer. It never needs to read the deck into context.

  1) SEARCH (candidates for Claude to choose from)
     python3 search_deck.py search "aortic dissection" "tear|tearing" "blood pressure differential"
         options: --shelf IM,Surgery   --max 40   --min 2   --include-low   --include-retired

     Retired cards (config.json "retire_tags") are hidden by default; the output says how
     many matched so Claude knows they exist.

     Each argument is one concept. Use | for synonyms inside a concept ("PE|pulmonary embol").
     Terms match at word starts (so "embol" hits embolism/embolus); terms of 3 letters or
     fewer must match a whole word ("PE" will not hit "peptide").

  2) TABLE (final, copy-paste block: Anki table + NID search string)
     python3 search_deck.py table 1234567890123:H 2345678901234 3456789012345:L
         NID alone  -> default Relevance from source + yield
         NID:H/M/L  -> Claude's override (🔴 HIGH / 🟠 MED / 🟡 LOW)
     Rows are re-sorted HIGH -> MED -> LOW, capped at 20, card text printed exactly as stored.
     Prints ONE nid: string covering every study card (suspended or not).

     Retire candidates go after --retire as NID="reason"; they get their own table
     (NID | Card Text | Retire Reasoning) and their own nid: string, and are removed from
     the study table:
     python3 search_deck.py table 111:H 222 --retire 333="outdated: now X" 444="too easy"

  3) INFO
     python3 search_deck.py info        (toolkit version, export date, age, counts, settings)

Reads anki_step2_master.json (written by export_anki_step2.py) and config.json in this folder.
Every search prints a Settings line (current_rotation from config.json, toolkit version).
"""

import datetime as dt
import errno
import glob
import json
import os
import re
import sys

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "config.json")
MASTER = os.path.join(HERE, "anki_step2_master.json")
MANIFEST = os.path.join(HERE, "_manifest.json")
STALE_DAYS = 7
CELL_MAX = 200

SRC_RANK = {"s2": 0, "sp": 1, "bc": 2, "sm": 3, "s1": 4, "pp": 4, "s3": 5}
YLD_RANK = {"high": 0, "mid": 1, "low": 3, "": 2}
LABEL = {"H": "🔴 HIGH", "M": "🟠 MED", "L": "🟡 LOW"}
LEGACY_SRC = {"s2g": "s2", "s1g": "s1", "?": "pp"}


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
    if os.path.exists(MASTER):
        return _read_json(MASTER), False
    seen, recs = set(), []
    paths = glob.glob(os.path.join(HERE, "anki_*.json")) or \
        glob.glob(os.path.join(HERE, "_legacy_v5_exports", "anki_*.json"))
    for p in sorted(paths):
        for r in _read_json(p):
            n = str(r["n"])
            if n in seen:
                continue
            seen.add(n)
            recs.append({"n": n, "t": r.get("t", ""), "s": LEGACY_SRC.get(r.get("s", ""), r.get("s", "")),
                         "y": r.get("y", ""), "st": "?"})
    if not recs:
        sys.exit("NO_DECK: anki_step2_master.json is missing in %s.\n"
                 "Open Anki and run the 'Refresh Step 2 Export' shortcut in this folder." % HERE)
    return recs, True


def freshness(legacy):
    if legacy:
        return ("⚠️ LEGACY split files in use (truncated text, no card state). "
                "Run the 'Refresh Step 2 Export' shortcut to build anki_step2_master.json.")
    try:
        m = _read_json(MANIFEST)
        ts = dt.datetime.fromisoformat(m["exported_at"])
        age = (dt.datetime.now(ts.tzinfo) - ts).days
        line = "Deck export: %s (%d day%s old) · %s notes" % (
            ts.strftime("%Y-%m-%d"), age, "" if age == 1 else "s", format(m.get("notes", 0), ","))
        if age > STALE_DAYS:
            line += " · ⚠️ STALE — run the 'Refresh Step 2 Export' shortcut with Anki open"
        return line
    except Exception:
        return "Deck export date unknown (no _manifest.json)."


def settings_line():
    cfg = {}
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            cfg = json.load(fh)
    except Exception:
        pass
    rot = (cfg.get("current_rotation") or "").strip() or "(not set)"
    return "Settings: current_rotation = %s · retire tags %s · toolkit v%s" % (
        rot, "set" if cfg.get("retire_tags") else "not set", VERSION)


# ─────────────────────────────── helpers ─────────────────────────────────────

def one_line(s, limit=CELL_MAX):
    s = re.sub(r"\s+", " ", s or "").replace("|", "/").replace("{{", "").replace("}}", "").strip()
    return s if len(s) <= limit else s[:limit].rstrip() + "…"


def default_label(r):
    s, y = r.get("s", ""), r.get("y", "")
    if s == "s2" and y == "high":
        return "H"
    if s == "s2" or (s in ("sp", "bc") and y in ("high", "mid")):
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


# ─────────────────────────────── commands ────────────────────────────────────

def cmd_search(argv):
    shelves, maxn, minhits, include_low, include_retired, groups = None, 40, None, False, False, []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--shelf":
            shelves = {s.strip().lower() for s in argv[i + 1].split(",")}; i += 2; continue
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
        sys.exit("usage: search_deck.py search \"concept\" \"synonym1|synonym2\" ...")
    if minhits is None:
        minhits = len(groups) if len(groups) <= 2 else max(2, (len(groups) + 1) // 2)

    recs, legacy = load()
    pats = [compile_group(g) for g in groups]
    hits, retired_hidden = [], []
    for r in recs:
        if shelves and not ({s.lower() for s in r.get("sh", [])} & shelves):
            continue
        if not include_low and r.get("y") == "low" and r.get("s") != "s2":
            continue
        t, x = r.get("t", ""), r.get("x", "")
        in_t = sum(1 for p in pats if p.search(t))
        in_x = sum(1 for p in pats if not p.search(t) and x and p.search(x))
        if in_t + in_x < minhits:
            continue
        if r.get("rt") and not include_retired:
            retired_hidden.append(r["n"])
            continue
        key = (-(in_t * 3 + in_x), SRC_RANK.get(r.get("s"), 6), YLD_RANK.get(r.get("y"), 2),
               r.get("st") == "susp", -r.get("mq", 0), -r.get("lp", 0))
        hits.append((key, in_t, in_x, r))
    hits.sort(key=lambda h: h[0])

    print(freshness(legacy))
    print(settings_line())
    print("Keywords searched: %s  (min concepts matched: %d)" % (" · ".join(groups), minhits))
    print("Matches: %d%s" % (len(hits), "" if len(hits) <= maxn else " — showing top %d" % maxn))
    if retired_hidden:
        print("Retired matches hidden: %d (%s) — rerun with --include-retired to view; never for study"
              % (len(retired_hidden), " OR ".join("nid:" + n for n in retired_hidden[:10])))
    print()
    if not hits:
        print("NO_MATCHES — broaden with synonyms (term1|term2) or lower --min.")
        return
    print("| # | NID | Card Text | Src | Yield | Shelf | Status | Hit |")
    print("|---|-----|-----------|-----|-------|-------|--------|-----|")
    for k, (_, in_t, in_x, r) in enumerate(hits[:maxn], 1):
        print("| %d | %s | %s | %s | %s | %s | %s | %d+%d |" % (
            k, r["n"], one_line(r["t"], 160), r.get("s", ""), r.get("y", "") or "—",
            ",".join(r.get("sh", [])) or "—", status(r), in_t, in_x))
    print("\nHit = concepts matched in card text + in Extra only. "
          "Next: python3 search_deck.py table NID[:H|M|L] ...")


def cmd_table(argv):
    if not argv:
        sys.exit('usage: search_deck.py table NID[:H|M|L] ... [--retire NID="reason" ...]')
    recs, legacy = load()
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
            continue                                # it's a retire candidate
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

    print("\n" + freshness(legacy))


def cmd_info():
    print("Toolkit version: %s" % VERSION)
    recs, legacy = load()
    print(freshness(legacy))
    print(settings_line())
    if not legacy and os.path.exists(MANIFEST):
        m = _read_json(MANIFEST)
        for k in ("by_source", "by_yield", "by_state", "by_shelf", "retired"):
            print("%s: %s" % (k, m.get(k)))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("search", "table", "info"):
        print(__doc__)
        sys.exit(1)
    {"search": lambda: cmd_search(sys.argv[2:]),
     "table": lambda: cmd_table(sys.argv[2:]),
     "info": cmd_info}[sys.argv[1]]()


if __name__ == "__main__":
    main()
