#!/usr/bin/env python3
"""
course_search.py  —  search your school's course material for the Step 1 Claude workflow

Put course files in  courses/<Block name>/  next to this script, for example
    courses/Cardio-Pulm/L04 Heart failure.pptx
    courses/Cardio-Pulm/Objectives week 3.pdf
Supported: .pptx (slides + speaker notes) · .pdf · .docx · .txt · .md
Images and scanned PDFs are listed as NEEDS_READ: Claude opens those files directly.

Claude runs this on the linked computer, the same way as search_deck_step1.py:

  1) LIST     python3 course_search.py list [--all]
              blocks, files, slide/page counts (indexes new or changed files first)

  2) SEARCH   python3 course_search.py search "heart failure|HFrEF" "BNP" [--block NAME | --all] [--max 12]
              same matching rules as the deck search: one concept per argument, | for synonyms.
              Without --block it searches config.json "current_block" (or every block if none is set).
              Output is ranked by file, with the matching slides/pages and a short snippet.

  3) DUMP     python3 course_search.py dump "Cardio-Pulm/L04 Heart failure.pptx" [--units 1-30]
              prints the full extracted text, one line per slide/page, labelled for 📘 source tags:
              s12 = slide 12 · p4 = page 4 · pt3 = part 3 (docx/txt, ~25 paragraphs per part)

Text is cached in courses/_index/ (delete that folder to rebuild). Nothing leaves your computer.
"""

import json
import os
import re
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

VERSION = "2.0.0"
HERE = os.path.dirname(os.path.abspath(__file__))
COURSES = os.path.join(HERE, "courses")
INDEX = os.path.join(COURSES, "_index")
CONFIG = os.path.join(HERE, "config.json")
TEXT_KINDS = {".pptx": "s", ".pdf": "p", ".docx": "pt", ".txt": "pt", ".md": "pt"}
IMAGE_KINDS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff"}
PARAS_PER_PART = 25
SNIP = 180


# ─────────────────────────────── helpers ─────────────────────────────────────

def cfg_block():
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            return (json.load(fh).get("current_block") or "").strip()
    except Exception:
        return ""


def one_line(s, limit=None):
    s = re.sub(r"\s+", " ", s or "").replace("|", "/").strip()
    return s if not limit or len(s) <= limit else s[:limit].rstrip() + "…"


def compile_group(arg):
    pats = []
    for term in [t.strip() for t in arg.split("|") if t.strip()]:
        esc = re.escape(term).replace(r"\ ", r"\s+")
        pats.append(r"\b%s\b" % esc if len(term) <= 3 else r"\b%s" % esc)
    return re.compile("|".join(pats), re.I)


def blocks():
    if not os.path.isdir(COURSES):
        return []
    return sorted(d for d in os.listdir(COURSES)
                  if os.path.isdir(os.path.join(COURSES, d)) and not d.startswith((".", "_")))


def files_in(block):
    out = []
    root = os.path.join(COURSES, block)
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith((".", "_"))]
        for fn in sorted(fns):
            if fn.startswith((".", "~$")):
                continue
            ext = os.path.splitext(fn)[1].lower()
            if ext in TEXT_KINDS or ext in IMAGE_KINDS:
                out.append(os.path.relpath(os.path.join(dp, fn), COURSES))
    return out


# ─────────────────────────────── extraction ──────────────────────────────────

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"
W_P = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"
W_T = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"


def _xml_text(z, name, tag=A):
    try:
        root = ET.fromstring(z.read(name))
    except Exception:
        return ""
    return " ".join(t.text for t in root.iter(tag) if t.text)


def extract_pptx(path):
    units = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        slides = sorted((n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                        key=lambda n: int(re.findall(r"\d+", n)[-1]))
        for n in slides:
            num = int(re.findall(r"\d+", n)[-1])
            text = _xml_text(z, n)
            notes = ""
            rels = "ppt/slides/_rels/slide%d.xml.rels" % num
            if rels in names:
                m = re.search(rb'Target="\.\./notesSlides/(notesSlide\d+\.xml)"', z.read(rels))
                if m:
                    notes = _xml_text(z, "ppt/notesSlides/" + m.group(1).decode())
                    notes = re.sub(r"\s*\b\d+\s*$", "", notes)  # drop trailing slide number
            units.append({"n": num, "text": one_line(text), "notes": one_line(notes)})
    return units


def extract_docx(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    paras = ["".join(t.text or "" for t in p.iter(W_T)) for p in root.iter(W_P)]
    return _chunk([p for p in paras if p.strip()])


def extract_txt(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        paras = [p for p in re.split(r"\n\s*\n|\n(?=#)", fh.read()) if p.strip()]
    return _chunk(paras)


def _chunk(paras):
    return [{"n": i // PARAS_PER_PART + 1, "text": one_line(" ".join(paras[i:i + PARAS_PER_PART]))}
            for i in range(0, len(paras), PARAS_PER_PART)]


def extract_pdf(path):
    try:
        import pypdf  # noqa
        reader = pypdf.PdfReader(path)
        return [{"n": i + 1, "text": one_line(pg.extract_text() or "")} for i, pg in enumerate(reader.pages)]
    except ImportError:
        pass
    try:
        out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
                             timeout=120).stdout
        return [{"n": i + 1, "text": one_line(t)} for i, t in enumerate(out.split("\f")) if i == 0 or t.strip()]
    except Exception:
        return None  # no PDF reader available -> NEEDS_READ


def index_file(rel):
    src = os.path.join(COURSES, rel)
    st = os.stat(src)
    cache = os.path.join(INDEX, rel + ".json")
    if os.path.exists(cache):
        try:
            with open(cache, encoding="utf-8") as fh:
                c = json.load(fh)
            if c.get("mtime") == int(st.st_mtime) and c.get("size") == st.st_size and c.get("v") == VERSION:
                return c
        except Exception:
            pass
    ext = os.path.splitext(rel)[1].lower()
    units, note = None, ""
    try:
        if ext == ".pptx":
            units = extract_pptx(src)
        elif ext == ".docx":
            units = extract_docx(src)
        elif ext in (".txt", ".md"):
            units = extract_txt(src)
        elif ext == ".pdf":
            units = extract_pdf(src)
            if units is not None and sum(len(u["text"]) for u in units) < 20 * max(1, len(units)):
                note = "little or no text (scanned or image-only PDF)"
    except Exception as e:
        units, note = None, "could not extract text (%s)" % e.__class__.__name__
    if ext in IMAGE_KINDS:
        note = "image file"
    c = {"v": VERSION, "file": rel, "label": TEXT_KINDS.get(ext, "img"), "mtime": int(st.st_mtime),
         "size": st.st_size, "units": units or [], "needs_read": bool(note) or units is None,
         "note": note or ("" if units is not None else "no text extractor available")}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    with open(cache, "w", encoding="utf-8") as fh:
        json.dump(c, fh)
    return c


def load_block(block):
    return [index_file(rel) for rel in files_in(block)]


def pick_blocks(argv):
    if "--all" in argv:
        return blocks(), "all blocks"
    if "--block" in argv:
        want = argv[argv.index("--block") + 1].strip().lower()
        match = [b for b in blocks() if b.lower() == want] or [b for b in blocks() if want in b.lower()]
        if match:
            return match, "block: " + ", ".join(match)
        return blocks(), "block '%s' not found — searched all blocks" % want
    cur = cfg_block()
    if cur:
        match = [b for b in blocks() if b.lower() == cur.lower()] or [b for b in blocks() if cur.lower() in b.lower()]
        if match:
            return match, "current block: " + ", ".join(match)
        return blocks(), "current block '%s' has no folder in courses/ — searched all blocks" % cur
    return blocks(), "all blocks (no current_block set)"


def no_courses():
    print("NO_COURSES: no course folders in %s.\nAdd files as courses/<Block name>/<file> "
          "(pptx, pdf, docx, txt, md), or attach the files to the chat instead." % COURSES)
    sys.exit(0)


# ─────────────────────────────── commands ────────────────────────────────────

def cmd_list(argv):
    bl, scope = pick_blocks(argv) if ("--block" in argv) else ((blocks(), "all blocks"))
    if not bl:
        no_courses()
    print("Course folder: %s · current_block in config: %s" % (scope, cfg_block() or "(none)"))
    for b in bl:
        recs = load_block(b)
        print("\n## %s  (%d file%s)" % (b, len(recs), "" if len(recs) == 1 else "s"))
        for c in recs:
            lab = {"s": "slides", "p": "pages", "pt": "parts"}.get(c["label"], "")
            flag = "  ⚠️ NEEDS_READ — %s" % c["note"] if c["needs_read"] else ""
            print("- %s · %d %s%s" % (c["file"], len(c["units"]), lab, flag))


def cmd_search(argv):
    groups, maxn, minhits, i = [], 12, None, 0
    while i < len(argv):
        a = argv[i]
        if a in ("--block",):
            i += 2; continue
        if a == "--all":
            i += 1; continue
        if a == "--max":
            maxn = int(argv[i + 1]); i += 2; continue
        if a == "--min":
            minhits = int(argv[i + 1]); i += 2; continue
        groups.append(a); i += 1
    if not groups:
        sys.exit('usage: course_search.py search "concept" "syn1|syn2" [--block NAME | --all]')
    bl, scope = pick_blocks(argv)
    if not bl:
        no_courses()
    if minhits is None:
        minhits = 1 if len(groups) == 1 else 2
    pats = [compile_group(g) for g in groups]
    results, needs = [], []
    for b in bl:
        for c in load_block(b):
            if c["needs_read"]:
                needs.append(c)
            hits, file_concepts = [], set()
            for u in c["units"]:
                body = u["text"] + " " + u.get("notes", "")
                matched = [j for j, p in enumerate(pats) if p.search(body)]
                if matched:
                    file_concepts.update(matched)
                    m = pats[matched[0]].search(body)
                    start = max(0, m.start() - 60)
                    hits.append((len(matched), u["n"], one_line(body[start:start + SNIP], SNIP)))
            if hits and len(file_concepts) >= minhits:
                score = 10 * len(file_concepts) + sum(h[0] for h in hits)
                results.append((score, c, sorted(hits, key=lambda h: (-h[0], h[1])), len(file_concepts)))
    results.sort(key=lambda r: -r[0])
    print("Course search — %s" % scope)
    print("Concepts: %s  (min concepts per file: %d)" % (" · ".join(groups), minhits))
    if not results:
        print("NO_COURSE_MATCHES — broaden synonyms, use --min 1, or --all.")
    for score, c, hits, nconc in results[:maxn]:
        lab = c["label"]
        nums = sorted(h[1] for h in hits)
        print("\n### %s  — %d/%d concepts · %d matching %s: %s" % (c["file"], nconc, len(groups), len(hits),
              {"s": "slides", "p": "pages", "pt": "parts"}.get(lab, "units"),
              ", ".join("%s%d" % (lab, n) for n in nums[:30]) + (" …" if len(nums) > 30 else "")))
        for k, n, snip in hits[:3]:
            print("  - %s%d (%d/%d): %s" % (lab, n, k, len(groups), snip))
    if needs:
        print("\nNEEDS_READ (no searchable text — open these directly if they could be relevant):")
        for c in needs:
            print("- %s (%s)" % (c["file"], c["note"]))
    print('\nNext: python3 course_search.py dump "<file>" to read a whole lecture before using it.')


def parse_units(spec):
    keep = set()
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            keep.update(range(int(a), int(b) + 1))
        elif part.strip():
            keep.add(int(part))
    return keep


def cmd_dump(argv):
    if not argv:
        sys.exit('usage: course_search.py dump "<Block>/<file>" [--units 1-30]')
    rel = argv[0].strip().strip("/")
    if not os.path.exists(os.path.join(COURSES, rel)):
        cands = [f for b in blocks() for f in files_in(b) if rel.lower() in f.lower()]
        if len(cands) != 1:
            sys.exit("NOT_FOUND: %s%s" % (rel, (" — did you mean: " + "; ".join(cands[:8])) if cands else ""))
        rel = cands[0]
    c = index_file(rel)
    keep = parse_units(argv[argv.index("--units") + 1]) if "--units" in argv else None
    print("# %s  (%d %s)" % (c["file"], len(c["units"]),
          {"s": "slides", "p": "pages", "pt": "parts"}.get(c["label"], "units")))
    if c["needs_read"]:
        print("⚠️ NEEDS_READ — %s. Open the file directly (stage it and read the pages)." % c["note"])
    for u in c["units"]:
        if keep and u["n"] not in keep:
            continue
        line = "[%s%d] %s" % (c["label"], u["n"], u["text"] or "(no text on this slide/page — may be a figure)")
        if u.get("notes"):
            line += "  || notes: " + u["notes"]
        print(line)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("list", "search", "dump"):
        print(__doc__)
        sys.exit(1)
    {"list": cmd_list, "search": cmd_search, "dump": cmd_dump}[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
