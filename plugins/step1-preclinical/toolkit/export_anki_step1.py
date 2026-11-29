#!/usr/bin/env python3
"""
export_anki_step1.py  —  ONE master file for the Step 1 / Preclerkship Claude project

Writes, next to this script:
    anki_step1_master.json   every AnKing Step 1 note (plus your own cards), one record each
    _manifest_step1.json     export timestamp + counts (Claude checks freshness here)

Settings live in config.json in this folder (personal tags, retire tags, yield overrides).
Every setting is optional: with the default config.json this works on any AnKing Step 1 deck.

RUN (Anki open, AnkiConnect add-on 2055492159 installed):
    double-click  "Refresh Step 1 Export.command"
    or:           python3 export_anki_step1.py

Offline mode (reads an unpacked collection database instead of AnkiConnect):
    python3 export_anki_step1.py --from-db /path/to/collection.anki2

WHICH NOTES ARE EXPORTED
    - every note with a #AK_Step1_v12 tag
    - your own notes: tagged with config "personal_tag_prefix" and NOT carrying an AnKing
      Step 2 / Step 3 tag (so personal Step 2 tags don't flood the Step 1 export)
    - Step 2-only AnKing notes only if config "include_step2" is true (exported as s = s2)

RECORD SCHEMA (keys omitted when empty to keep the file small)
    n   note ID (string)  -> the NID
    t   card text: front/Text field, HTML stripped, cloze markers removed (answer kept)
    x   Extra / Back Extra field, cleaned, max 400 chars
    s   s1 = AnKing Step 1 note · pp = your own note · s2 = AnKing Step 2-only note
    r   resource tags on the note: fa FirstAid · uw UWorld · nb NBME · pa Pathoma ·
        sp SketchyPharm · sm SketchyMicro · sk other Sketchy (Path/Biochem/...) ·
        bb Boards&Beyond · bc Bootcamp · px Pixorize · ph Physeo · am AMBOSS
    y   yield: high | mid | low | ""   (config yield_override_tags win, then AnKing
        #Low/HighYield tiers: 1 and 2 = high, 3 = mid, 4 and 5 = low)
    q   number of linked board questions: UWorld Step QIDs + UWSA + NBME forms / Free 120
    sy  systems and disciplines (Cardio, Pulm, Renal, GI, Endo, Repro, MSK-Derm, Neuro,
        Psych, HemeOnc, Immuno, Micro, Pharm, Biochem, Genetics, Path, Biostats-Ethics,
        Embryo, Anatomy), from ^Systems and resource chapter tags
    st  active | new | susp   (susp = every card of the note is suspended)
    lp  1 if any card has 3+ lapses or the leech tag
    mq  1 if the Missed Questions field (config "missed_questions_field") is filled in
    fl  1 if any card is flagged
    rt  1 if the note has a config "retire_tags" tag (retired on purpose; never study material)
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import sqlite3
import sys
import urllib.request
from collections import Counter

VERSION = "s1-v1"
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, "anki_step1_master.json")
MANIFEST = os.path.join(HERE, "_manifest_step1.json")
CONFIG = os.path.join(HERE, "config.json")
ANKICONNECT = "http://127.0.0.1:8765"

TEXT_FIELDS = ("Text", "Front", "Question", "Header", "Word")
EXTRA_FIELDS = ("Extra", "Back Extra", "Back", "Extra 1", "Remarks", "Footer")
EXTRA_MAX = 400
TEXT_MAX = 1500

S1 = "#ak_step1_v12"
OTHER_AK = ("#ak_step2_v12", "#ak_step3_v12")

AK_TIERS = {"1-highyield": "high", "2-relativelyhighyield": "high",
            "3-highyield-temporary": "mid", "4-loweryield": "low", "5-lowyield": "low"}

RESOURCES = [  # (tag segment after #AK_Step1_v12::, code)
    ("#firstaid", "fa"), ("#uworld", "uw"), ("#nbme", "nb"), ("#pathoma", "pa"),
    ("#sketchypharm", "sp"), ("#sketchymicro", "sm"), ("#sketchy", "sk"),
    ("#b&b", "bb"), ("#bootcamp", "bc"), ("#pixorize", "px"), ("#physeo", "ph"),
    ("#amboss", "am"),
]
# resources whose 3rd tag level is a chapter that names a system or discipline, in tiers of
# reliability: a note takes its systems from the first tier where any are found
SYSTEM_TIERS = [
    ("^systems", "#firstaid"),
    ("#pathoma", "#sketchypath", "#b&b", "#bootcamp", "#sketchypharm", "#sketchymicro",
     "#sketchybiochem", "#sketchyanatomy", "#sketchyphysiology"),
    ("#physeo", "#pixorize", "#ninjanerd"),
]
WHOLE_RESOURCE_SYSTEM = {"#sketchypharm": "Pharm", "#sketchymicro": "Micro",
                         "#sketchybiochem": "Biochem", "#sketchyanatomy": "Anatomy"}

# token prefixes -> system; a trailing "=" means the token must match exactly
SYSTEM_TOKENS = [
    ("Biostats-Ethics", ["biostat", "public", "epidem", "ethic", "behavior"]),
    ("Genetics", ["genetic"]),
    ("Immuno", ["immun"]),
    ("Micro", ["micro", "infect", "bacteri", "virus", "viral", "fung", "parasit"]),
    ("Pharm", ["pharm", "anesthes"]),
    ("Biochem", ["biochem", "metabol", "cell=", "molecular", "vitamin", "nutrition"]),
    ("Embryo", ["embryo"]),
    ("Anatomy", ["anatom"]),
    ("Path", ["pathology=", "inflamm", "neoplas", "growth"]),
    ("Cardio", ["cardi", "vascular"]),
    ("Pulm", ["respir", "pulm"]),
    ("Renal", ["renal", "nephro", "kidney"]),
    ("GI", ["gastro", "gi=", "hepat", "liver", "pancrea", "exocrine", "gallbladder"]),
    ("Endo", ["endocrin"]),
    ("Repro", ["repro", "female", "male=", "breast", "gu="]),
    ("MSK-Derm", ["musculo", "msk=", "derm", "skin", "connective"]),
    ("Neuro", ["neuro", "special", "ophthalm"]),
    ("Psych", ["psych"]),
    ("HemeOnc", ["hemat", "heme", "onc", "blood", "myeloid", "lymphoid", "rbc=", "wbc=",
                 "coag", "hemostasis"]),
]


# ─────────────────────────────── config ──────────────────────────────────────

DEFAULT_CONFIG = {
    "personal_tag_prefix": "",
    "retire_tags": [],
    "yield_override_tags": {"high": [], "mid": [], "low": []},
    "missed_questions_field": "Missed Questions",
    "include_step2": False,
}


def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(CONFIG):
        with open(CONFIG, encoding="utf-8") as fh:
            user = json.load(fh)
        for k, v in user.items():
            if not k.startswith("_"):
                cfg[k] = v
    cfg["personal_tag_prefix"] = (cfg.get("personal_tag_prefix") or "").strip().lower()
    cfg["retire_tags"] = [t.strip().lower() for t in cfg.get("retire_tags") or [] if t.strip()]
    yo = cfg.get("yield_override_tags") or {}
    cfg["yield_override_tags"] = {k: [t.strip().lower() for t in yo.get(k, []) if t.strip()]
                                  for k in ("high", "mid", "low")}
    return cfg


# ─────────────────────────────── text cleaning ───────────────────────────────

CLOZE = re.compile(r"\{\{c\d+::((?:(?!\{\{c\d+::).)*?)(?:::[^{}]*?)?\}\}", re.S)


def clean(raw, limit=None):
    if not raw:
        return ""
    s = raw
    for _ in range(5):                                  # nested clozes
        new = CLOZE.sub(r"\1", s)
        if new == s:
            break
        s = new
    s = re.sub(r"\[sound:[^\]]*\]", " ", s)
    s = re.sub(r"<(br|/div|/li|/p|/tr)\b[^>]*>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = s.replace("{{", "").replace("}}", "")          # never let cloze syntax through
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[:limit].rstrip() + "…"
    return s


def first_field(fields, names):
    for name in names:
        v = fields.get(name, "")
        if v and v.strip():
            return v
    return ""


# ─────────────────────────────── tag classification ──────────────────────────

def in_scope(tags, cfg):
    low = [t.lower() for t in tags]
    if any(t.startswith(S1) for t in low):
        return True
    other_ak = any(t.startswith(OTHER_AK) for t in low)
    if cfg["include_step2"] and other_ak:
        return True
    pref = cfg["personal_tag_prefix"]
    return bool(pref) and not other_ak and any(t.startswith(pref) for t in low)


def chapter_systems(segment):
    tokens = [t for t in re.split(r"[^a-z]+", segment.lower()) if t]
    found = set()
    for system, keys in SYSTEM_TOKENS:
        for k in keys:
            exact = k.endswith("=")
            k = k.rstrip("=")
            if any((tok == k) if exact else tok.startswith(k) for tok in tokens):
                found.add(system)
                break
    return found


def classify(tags, cfg):
    low = [t.lower() for t in tags]
    is_s1 = any(t.startswith(S1) for t in low)
    if is_s1:
        src = "s1"
    elif any(t.startswith(OTHER_AK) for t in low):
        src = "s2"
    else:
        src = "pp"

    res, qids, tiers = set(), set(), []
    sys_tiers = [set() for _ in SYSTEM_TIERS]
    for t in low:
        p = t.split("::")
        if p[0] != S1 or len(p) < 2:
            continue
        seg = p[1]
        for prefix, code in RESOURCES:
            if seg.startswith(prefix):
                res.add(code)
                break
        tier = next((i for i, srcs in enumerate(SYSTEM_TIERS) if seg in srcs), None)
        if tier is not None:
            if seg in WHOLE_RESOURCE_SYSTEM:
                sys_tiers[tier].add(WHOLE_RESOURCE_SYSTEM[seg])
            elif len(p) > 2:
                sys_tiers[tier] |= chapter_systems(p[2])
        if seg == "#low/highyield" and len(p) > 2 and p[2] in AK_TIERS:
            tiers.append(AK_TIERS[p[2]])
        if seg == "#uworld" and len(p) > 2 and p[2] != "comlex":
            qids.add("::".join(p[2:4]))                 # Step::<QID> or #UWSA3
        if seg == "#nbme" and len(p) > 2:
            qids.add("nbme::" + p[2])

    yo = cfg["yield_override_tags"]
    hit = lambda keys: any(k in t for k in keys for t in low)
    if hit(yo["low"]):
        y = "low"
    elif hit(yo["high"]):
        y = "high"
    elif hit(yo["mid"]):
        y = "mid"
    elif tiers:
        y = "high" if "high" in tiers else ("mid" if "mid" in tiers else "low")
    else:
        y = ""

    systems = set(next((s for s in sys_tiers if s), set()))  # most reliable tier that has any
    for t in low:                                       # Sketchy Pharm/Micro always add their discipline
        p = t.split("::")
        if p[0] == S1 and len(p) > 1 and p[1] in WHOLE_RESOURCE_SYSTEM:
            systems.add(WHOLE_RESOURCE_SYSTEM[p[1]])

    leech = "leech" in low
    retired = any(t.startswith(rt) for rt in cfg["retire_tags"] for t in low)
    return src, sorted(res), y, len(qids), sorted(systems), leech, retired


# ─────────────────────────────── data sources ────────────────────────────────

def ac(action, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode()
    req = urllib.request.Request(ANKICONNECT, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.load(r)
    except Exception as e:
        sys.exit("\nERROR: could not reach AnkiConnect at %s (%s).\n"
                 "Open Anki (with the AnkiConnect add-on, code 2055492159) and run again.\n"
                 % (ANKICONNECT, e))
    if res.get("error"):
        sys.exit("AnkiConnect error on %s: %s" % (action, res["error"]))
    return res["result"]


def root_query(cfg):
    parts = ['"tag:#AK_Step1_v12*"']
    if cfg["personal_tag_prefix"]:
        parts.append('"tag:%s*"' % cfg["personal_tag_prefix"])
    if cfg["include_step2"]:
        parts.append('"tag:#AK_Step2_v12*" OR "tag:#AK_Step3_v12*"')
    return " OR ".join(parts)


def load_ankiconnect(cfg):
    print("Connecting to AnkiConnect ...")
    rq = root_query(cfg)
    nids = ac("findNotes", query=rq)
    print("  %d notes match the search" % len(nids))
    notes = []
    for i in range(0, len(nids), 500):
        for n in ac("notesInfo", notes=nids[i:i + 500]):
            notes.append({"id": n["noteId"], "tags": n.get("tags", []),
                          "fields": {k: v["value"] for k, v in n.get("fields", {}).items()}})
        print("  fetched %d/%d" % (min(i + 500, len(nids)), len(nids)), end="\r")
    print()
    q = lambda s: set(ac("findNotes", query="(%s) %s" % (rq, s)))
    state = {"unsusp": q("-is:suspended"), "reviewed": q("-is:suspended -is:new"),
             "lapses": q("prop:lapses>=3"), "flag": q("-flag:0")}
    return notes, state


def load_db(path, cfg):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    fnames = {}
    try:
        for ntid, name, ord_ in con.execute("select ntid, name, ord from fields"):
            fnames.setdefault(ntid, {})[ord_] = name
    except sqlite3.OperationalError:                   # older collections: models JSON in col
        models = json.loads(con.execute("select models from col").fetchone()[0])
        for mid, m in models.items():
            fnames[int(mid)] = {f["ord"]: f["name"] for f in m["flds"]}
    notes = []
    for nid, mid, tags, flds in con.execute("select id, mid, tags, flds from notes"):
        tl = tags.split()
        if not in_scope(tl, cfg):
            continue
        names = fnames.get(mid, {})
        notes.append({"id": nid, "tags": tl,
                      "fields": {names.get(i, str(i)): v for i, v in enumerate(flds.split("\x1f"))}})
    state = {"unsusp": set(), "reviewed": set(), "lapses": set(), "flag": set()}
    for nid, queue, typ, lapses, flags in con.execute(
            "select nid, queue, type, lapses, flags from cards"):
        if queue != -1:
            state["unsusp"].add(nid)
            if typ != 0:
                state["reviewed"].add(nid)
        if lapses >= 3:
            state["lapses"].add(nid)
        if flags & 7:
            state["flag"].add(nid)
    return notes, state


# ─────────────────────────────── build + write ───────────────────────────────

def build(notes, state, cfg):
    out = []
    mq_field = (cfg.get("missed_questions_field") or "").strip()
    for n in notes:
        if not in_scope(n["tags"], cfg):
            continue
        f = n["fields"]
        text = clean(first_field(f, TEXT_FIELDS), TEXT_MAX)
        extra = clean(first_field(f, EXTRA_FIELDS), EXTRA_MAX)
        if not text:
            text, extra = extra, ""
        if not text:
            continue                                   # image-only note, nothing searchable
        src, res, y, q, sy, leech, retired = classify(n["tags"], cfg)
        nid = n["id"]
        if nid not in state["unsusp"]:
            st = "susp"
        elif nid in state["reviewed"]:
            st = "active"
        else:
            st = "new"
        rec = {"n": str(nid), "t": text, "s": src, "y": y, "st": st}
        if extra:
            rec["x"] = extra
        if res:
            rec["r"] = res
        if q:
            rec["q"] = q
        if sy:
            rec["sy"] = sy
        if leech or nid in state["lapses"]:
            rec["lp"] = 1
        if mq_field and clean(f.get(mq_field, "")):
            rec["mq"] = 1
        if nid in state["flag"]:
            rec["fl"] = 1
        if retired:
            rec["rt"] = 1
        out.append(rec)
    out.sort(key=lambda r: int(r["n"]))
    return out


def write(recs, source, cfg):
    tmp = MASTER + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                                     for r in recs) + "\n]\n")
    os.replace(tmp, MASTER)
    c = lambda k: dict(Counter(r.get(k, "") for r in recs).most_common())
    manifest = {
        "file": os.path.basename(MASTER),
        "exporter": "export_anki_step1_" + VERSION,
        "exported_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": source,
        "notes": len(recs),
        "size_mb": round(os.path.getsize(MASTER) / 1e6, 2),
        "by_source": c("s"), "by_yield": c("y"), "by_state": c("st"),
        "by_system": dict(Counter(s for r in recs for s in r.get("sy", [])).most_common()),
        "no_system_tag": sum(1 for r in recs if not r.get("sy")),
        "question_linked": sum(1 for r in recs if r.get("q")),
        "leech_or_3plus_lapses": sum(1 for r in recs if r.get("lp")),
        "missed_question_linked": sum(1 for r in recs if r.get("mq")),
        "retired": sum(1 for r in recs if r.get("rt")),
        "retire_tags_configured": bool(cfg["retire_tags"]),
    }
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-db", help="read an unpacked collection file instead of AnkiConnect")
    args = ap.parse_args()
    cfg = load_config()
    notes, state = load_db(args.from_db, cfg) if args.from_db else load_ankiconnect(cfg)
    recs = build(notes, state, cfg)
    if not recs:
        sys.exit("No AnKing Step 1 notes found. Is the AnKing Step 1 deck (v12 tags) in this Anki profile?")
    src = "db:" + os.path.basename(args.from_db) if args.from_db else "AnkiConnect (live)"
    m = write(recs, src, cfg)
    print("\nWrote %d notes -> %s (%.1f MB)" % (len(recs), os.path.basename(MASTER), m["size_mb"]))
    print("Sources: %s" % m["by_source"])
    print("Yield:   %s" % m["by_yield"])
    print("States:  %s" % m["by_state"])
    print("Linked to UWorld/NBME questions: %d" % m["question_linked"])
    print("Retired: %d%s" % (m["retired"], "" if m["retire_tags_configured"]
                             else "  (no retire_tags set in config.json)"))
    print("Done — the Step 1 Claude project will now search this export.")


if __name__ == "__main__":
    main()
