#!/bin/bash
# The installed loader. Fetches the hook, its limits and its words from how-we-build main
# at most every 10 minutes, runs one of them, and always exits 0. No network: the last copy
# runs. `size-hook.sh trim.py` runs the trimmer; with no name it runs hook.py.
d="$HOME/.cache/juku-size-hook"; mkdir -p "$d" 2>/dev/null
from="${JUKU_SIZE_HOOK_URL:-https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook}"
if [ -z "$(find "$d/fetched" -mmin -10 2>/dev/null)" ]; then
  touch "$d/fetched"
  for f in hook.py limits.json trim.py compact.md method.md; do
    # A copy is swapped in only when it arrived whole; a failed one is written over next time.
    curl -fsSL -m 5 "$from/$f" -o "$d/$f.new" 2>/dev/null && mv -f "$d/$f.new" "$d/$f" &
  done
  wait
fi
run="${1:-hook.py}"
out=$(timeout 8 python3 -I "$d/$run" 2>"$d/last-error-$run") && [ -n "$out" ] && printf '%s\n' "$out"
exit 0
