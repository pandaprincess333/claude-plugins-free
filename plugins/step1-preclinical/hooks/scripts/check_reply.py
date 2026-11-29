#!/usr/bin/env python3
"""Stop hook for the step1-preclinical plugin (runs in Cowork and Claude Code, not regular chat).

Checks the reply Claude just finished, since the last real user message:
  1. No cloze syntax ({{c1::  or  c1::) anywhere in the reply text.
  2. If the reply contains an Anki NID string ("nid:"), search_deck_step1.py table must
     have been run during this turn (so NIDs were not typed by hand).

On a violation it blocks once with a reason, so Claude fixes the reply.
Any error or unexpected transcript format -> allow (never traps the session).
"""
import json
import re
import sys

CLOZE = re.compile(r"\{\{\s*c\d+::|\bc\d+::")
NID_STRING = re.compile(r"\bnid:\s*\d{6,}")


def allow():
    sys.exit(0)


def block(reason):
    print(json.dumps({"decision": "block", "reason": reason}))
    sys.exit(0)


def content_list(entry):
    msg = entry.get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return content if isinstance(content, list) else []


def is_real_user(entry):
    if entry.get("type") != "user":
        return False
    items = content_list(entry)
    if not items:
        return False
    return not all(isinstance(i, dict) and i.get("type") == "tool_result" for i in items)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        allow()
    if data.get("stop_hook_active"):
        allow()  # already blocked once this turn; don't loop
    path = data.get("transcript_path")
    if not path:
        allow()

    entries = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        allow()

    # Entries after the last real user message = this turn
    start = 0
    for i, e in enumerate(entries):
        if is_real_user(e):
            start = i + 1
    turn = entries[start:]

    texts, commands = [], []
    for e in turn:
        if e.get("type") != "assistant":
            continue
        for item in content_list(e):
            if not isinstance(item, dict):
                continue
            if item.get("type") == "text":
                texts.append(item.get("text", ""))
            elif item.get("type") == "tool_use":
                commands.append(json.dumps(item.get("input", {})))

    reply = "\n".join(texts)
    if not reply:
        allow()

    if CLOZE.search(reply):
        block("step1-preclinical check: the reply contains cloze syntax (c1:: or double curly braces). "
              "Rewrite every proposed card as a plain declarative sentence and resend the reply.")

    if NID_STRING.search(reply):
        ran_table = any(re.search(r"search_deck(_step1)?\.py", c) and "table" in c for c in commands)
        if not ran_table:
            block("step1-preclinical check: the reply contains an Anki NID string, but search_deck_step1.py table "
                  "was not run this turn. Run it with the chosen NIDs and paste its output verbatim "
                  "instead of hand-typed NIDs.")
    allow()


if __name__ == "__main__":
    main()
