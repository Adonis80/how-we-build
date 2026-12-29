#!/bin/bash
# The installed loader. Fetches the hook and its limits from how-we-build main at
# most every 10 minutes, runs them, and always exits 0. No network: the last copy runs.
d="$HOME/.cache/juku-size-hook"; mkdir -p "$d" 2>/dev/null
from="${JUKU_SIZE_HOOK_URL:-https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook}"
if [ -z "$(find "$d/fetched" -mmin -10 2>/dev/null)" ]; then
  touch "$d/fetched"
  for f in hook.py limits.json; do
    curl -fsSL -m 5 "$from/$f" -o "$d/$f.$$" 2>/dev/null && mv -f "$d/$f.$$" "$d/$f" || rm -f "$d/$f.$$"
  done
fi
out=$(timeout 5 python3 -I "$d/hook.py" 2>"$d/last-error") && [ -n "$out" ] && printf '%s\n' "$out"
exit 0
