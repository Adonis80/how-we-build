#!/usr/bin/env python3
"""Puts the size hook into ~/.claude/settings.json. A cloud environment's setup script runs:

    curl -fsSL -m 20 --retry 3 https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook/install.py | python3 -I - || true
"""
import json
import os
import urllib.request

URL = os.environ.get("JUKU_SIZE_HOOK_URL", "https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook")
home = os.path.expanduser("~/.claude")
loader = os.path.join(home, "size-hook.sh")
settings = os.path.join(home, "settings.json")

os.makedirs(home, exist_ok=True)
body = urllib.request.urlopen(URL + "/run.sh", timeout=20).read()
with open(loader, "wb") as f:
    f.write(body)

try:
    with open(settings, encoding="utf-8") as f:
        s = json.load(f)
except FileNotFoundError:
    s = {}
hooks = s.get("hooks") or {}
# Take out any earlier size hook, the old blocking one included.
for event in list(hooks):
    for group in hooks[event]:
        group["hooks"] = [h for h in group.get("hooks", [])
                          if "size.py" not in h.get("command", "") and "size-hook" not in h.get("command", "")]
    hooks[event] = [g for g in hooks[event] if g["hooks"]]
    if not hooks[event]:
        del hooks[event]
for event in ("PostToolUse", "UserPromptSubmit"):
    hooks.setdefault(event, []).append(
        {"hooks": [{"type": "command", "command": f'bash "{loader}" || true', "timeout": 20}]})
s["hooks"] = hooks
with open(settings, "w", encoding="utf-8") as f:
    json.dump(s, f, indent=2)
print("size hook installed")
