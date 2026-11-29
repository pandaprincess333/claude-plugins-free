#!/usr/bin/env python3
"""
export_anki_step2.py  —  ONE master file for the Step 2 CK / shelf Claude workflow

Writes, next to this script:
    anki_step2_master.json   every AnKing Step 2 note (plus Step 1 foundations and your own
                             cards), one record each
    _manifest.json           export timestamp + counts (Claude checks freshness here)

Settings live in config.json in this folder (personal tags, retire tags, yield overrides).
Every setting is optional: with the default config.json this works on any AnKing v12 deck.

RUN (Anki open, AnkiConnect add-on 2055492159 installed):
    double-click  "Refresh Step 2 Export.command"   (Mac)
                  "Refresh Step 2 Export (Windows).bat"
    or:           python3 export_anki_step2.py

Offline mode (reads an unpacked collection database instead of AnkiConnect):
    python3 export_anki_step2.py --from-db /path/to/collection.anki2

WHICH NOTES ARE EXPORTED
    - every note with a #AK_Step2_v12 tag
    - #AK_Step1_v12 notes (Step 1 foundations) unless config "include_step1" is false
    - #AK_Step3_v12 notes unless config "include_step3" is false
    - your own notes: tagged with config "personal_tag_prefix"

RECORD SCHEMA (keys omitted when empty to keep the file small)
    n   note ID (string)  -> the NID
    t   card text: front/Text field, HTML stripped, cloze markers removed (answer kept)
    x   Extra / Back Extra field, cleaned, max 400 chars
    s   source tier:  s2 = any #AK_Step2_v12 tag (Step 2 / shelf card)
                      sp = SketchyPharm (Step 1)     bc = Bootcamp (Step 1)
                      sm = SketchyMicro (Step 1)     s1 = other Step 1 resource
                      s3 = Step 3 only               pp = your own card, no AnKing source tag
    y   yield: high | mid | low | ""   (config yield_override_tags win, then AnKing
        ^HighYield tiers, then Step 2 !Shelf::#Cards_AnKing_Did / _Skipped)
    sh  shelves from #AK_Step2_v12::!Shelf::<X>  (IM, Surgery, Neuro, Psych, Peds, ObGyn, FM, EM)
    sj  subjects from #AK_Step2_v12::#Subjects::<X> or Step 1 #Bootcamp::<X>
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

VERSION = "1.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, "anki_step2_master.json")
MANIFEST = os.path.join(HERE, "_manifest.json")
CONFIG = os.path.join(HERE, "config.json")
ANKICONNECT = "http://127.0.0.1:8765"

TEXT_FIELDS = ("Text", "Front", "Question", "Header", "Word")
EXTRA_FIELDS = ("Extra", "Back Extra", "Back", "Extra 1", "Remarks", "Footer")
EXTRA_MAX = 400
TEXT_MAX = 1500

AK_TIERS = {"1-highyield": "high", "2-relativelyhighyield": "high",
            "3-highyield-temporary": "mid", "4-loweryield": "low", "5-lowyield": "low"}

DEFAULT_CONFIG = {
    "current_rotation": "",
    "personal_tag_prefix": "",
    "retire_tags": [],
    "yield_override_tags": {"high": [], "mid": [], "low": []},
    "missed_questions_field": "Missed Questions",
    "include_step1": True,
    "include_step3": True,
}


# ─────────────────────────────── config ──────────────────────────────────────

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


def root_query(cfg):
    parts = ['"tag:#AK_Step2_v12*"']
    if cfg.get("include_step1", True):
        parts.append('"tag:#AK_Step1_v12*"')
    if cfg.get("include_step3", True):
        parts.append('"tag:#AK_Step3_v12*"')
    if cfg["personal_tag_prefix"]:
        parts.append('"tag:%s*"' % cfg["personal_tag_prefix"])
    return " OR ".join(parts)


def in_scope(low_tags, cfg):
    def has(p):
        return any(t.startswith(p) for t in low_tags)
    if has("#ak_step2_v12"):
        return True
    if cfg.get("include_step1", True) and has("#ak_step1_v12"):
        return True
    if cfg.get("include_step3", True) and has("#ak_step3_v12"):
        return True
    return bool(cfg["personal_tag_prefix"]) and has(cfg["personal_tag_prefix"])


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

def classify(tags, cfg):
    low = [t.lower() for t in tags]

    def has(prefix):
        return any(t.startswith(prefix) for t in low)

    def any_part(needles):
        return any(n in t for n in needles for t in low)

    if has("#ak_step2_v12"):
        src = "s2"
    elif has("#ak_step1_v12::#sketchypharm"):
        src = "sp"
    elif has("#ak_step1_v12::#bootcamp"):
        src = "bc"
    elif has("#ak_step1_v12::#sketchymicro"):
        src = "sm"
    elif has("#ak_step1_v12"):
        src = "s1"
    elif has("#ak_step3_v12"):
        src = "s3"
    else:
        src = "pp"

    yo = cfg["yield_override_tags"]
    y = ""
    if any_part(yo["low"]):
        y = "low"
    elif any_part(yo["high"]):
        y = "high"
    elif any_part(yo["mid"]):
        y = "mid"
    else:
        tiers = [AK_TIERS[t.split("::")[-1]] for t in low if t.split("::")[-1] in AK_TIERS]
        if tiers:
            y = "high" if "high" in tiers else ("mid" if "mid" in tiers else "low")
        elif has("#ak_step2_v12::!shelf::#cards_anking_did"):
            y = "high"
        elif has("#ak_step2_v12::!shelf::#cards_anking_skipped"):
            y = "low"

    shelves, subjects = set(), set()
    for t in tags:
        p = t.split("::")
        pl = [x.lower() for x in p]
        if pl[:2] == ["#ak_step2_v12", "!shelf"] and len(p) > 2 and not p[2].startswith("#"):
            shelves.add(p[2])
        if pl[:2] == ["#ak_step2_v12", "#subjects"] and len(p) > 2 and not p[2].startswith("*"):
            subjects.add(p[2].replace("_", " "))
        if pl[:2] == ["#ak_step1_v12", "#bootcamp"] and len(p) > 2:
            subjects.add(p[2].replace("_", " "))
    leech = any(t == "leech" for t in low)
    retired = any(t.startswith(r) for r in cfg["retire_tags"] for t in low)
    return src, y, sorted(shelves), sorted(subjects), leech, retired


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


def load_ankiconnect(cfg):
    query = root_query(cfg)
    print("Connecting to AnkiConnect ...")
    nids = ac("findNotes", query=query)
    print("  %d notes in scope" % len(nids))
    notes = []
    for i in range(0, len(nids), 500):
        for n in ac("notesInfo", notes=nids[i:i + 500]):
            notes.append({"id": n["noteId"], "tags": n.get("tags", []),
                          "fields": {k: v["value"] for k, v in n.get("fields", {}).items()}})
        print("  fetched %d/%d" % (min(i + 500, len(nids)), len(nids)), end="\r")
    print()
    q = lambda s: set(ac("findNotes", query="(%s) %s" % (query, s)))
    state = {
        "unsusp": q("-is:suspended"),
        "reviewed": q("-is:suspended -is:new"),
        "lapses": q("prop:lapses>=3"),
        "flag": q("-flag:0"),
    }
    return notes, state


def load_db(path, cfg):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    fnames = {}
    for ntid, name, ord_ in con.execute("select ntid, name, ord from fields"):
        fnames.setdefault(ntid, {})[ord_] = name
    notes = []
    for nid, mid, tags, flds in con.execute("select id, mid, tags, flds from notes"):
        tl = tags.split()
        if not in_scope([t.lower() for t in tl], cfg):
            continue
        vals = flds.split("\x1f")
        names = fnames.get(mid, {})
        notes.append({"id": nid, "tags": tl,
                      "fields": {names.get(i, str(i)): v for i, v in enumerate(vals)}})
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
    missed_field = cfg.get("missed_questions_field") or "Missed Questions"
    out = []
    for n in notes:
        f = n["fields"]
        text = clean(first_field(f, TEXT_FIELDS), TEXT_MAX)
        extra = clean(first_field(f, EXTRA_FIELDS), EXTRA_MAX)
        if not text:
            text, extra = extra, ""
        if not text:
            continue                                   # image-only note, nothing searchable
        src, y, sh, sj, leech, retired = classify(n["tags"], cfg)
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
        if sh:
            rec["sh"] = sh
        if sj:
            rec["sj"] = sj
        if leech or nid in state["lapses"]:
            rec["lp"] = 1
        if clean(f.get(missed_field, "")):
            rec["mq"] = 1
        if nid in state["flag"]:
            rec["fl"] = 1
        if retired:
            rec["rt"] = 1
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-db", help="read an unpacked collection sqlite file instead of AnkiConnect")
    args = ap.parse_args()

    cfg = load_config()
    notes, state = load_db(args.from_db, cfg) if args.from_db else load_ankiconnect(cfg)
    recs = build(notes, state, cfg)
    if not any(r["s"] == "s2" for r in recs):
        sys.exit("\nNo AnKing Step 2 notes found (#AK_Step2_v12 tags). Open the Anki profile that "
                 "has the AnKing deck (v12 or later) and run again.\n")
    recs.sort(key=lambda r: int(r["n"]))

    tmp = MASTER + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"))
                                     for r in recs) + "\n]\n")
    os.replace(tmp, MASTER)

    c = lambda k: dict(Counter(r.get(k, "") for r in recs).most_common())
    shelves = Counter(s for r in recs for s in r.get("sh", []))
    manifest = {
        "file": os.path.basename(MASTER),
        "exporter": "export_anki_step2 " + VERSION,
        "exported_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": "db:" + os.path.basename(args.from_db) if args.from_db else "AnkiConnect (live)",
        "notes": len(recs),
        "size_mb": round(os.path.getsize(MASTER) / 1e6, 2),
        "by_source": c("s"), "by_yield": c("y"), "by_state": c("st"),
        "by_shelf": dict(shelves.most_common()),
        "leech_or_3plus_lapses": sum(1 for r in recs if r.get("lp")),
        "missed_question_linked": sum(1 for r in recs if r.get("mq")),
        "retired": sum(1 for r in recs if r.get("rt")),
        "retire_tags_configured": bool(cfg["retire_tags"]),
        "personal_tag_prefix": cfg["personal_tag_prefix"],
    }
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2)

    print("\nWrote %d notes -> %s (%.1f MB)" % (len(recs), os.path.basename(MASTER), manifest["size_mb"]))
    print("Sources: %s" % manifest["by_source"])
    print("States:  %s" % manifest["by_state"])
    print("Retired: %d" % manifest["retired"])
    print("Done — Claude will now search this export.")


if __name__ == "__main__":
    main()
