#!/bin/bash
# Double-click to refresh the Step 1 export. Run it whenever you've changed cards (weekly is fine).
cd "$(dirname "$0")" || exit 1
if ! curl -s -m 3 http://127.0.0.1:8765 >/dev/null; then
  echo "Opening Anki..."; open -a Anki
  for i in {1..20}; do sleep 2; curl -s -m 2 http://127.0.0.1:8765 >/dev/null && break; done
fi
/usr/bin/env python3 export_anki_step1.py || { read -n 1 -s -r -p "Export failed. Press any key to close."; exit 1; }
echo; read -n 1 -s -r -p "Press any key to close."
