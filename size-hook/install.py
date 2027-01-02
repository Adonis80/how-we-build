#!/usr/bin/env python3
"""Puts the long-session method on a machine, for every repository opened there:
the size hook (which also holds a builder to build, push, then check), the method said at each start and after each shortening, the
result trimmer, what to keep when memory is shortened, the
400,000 window, the output cap, and the helpers scout, maker and walker.

A cloud environment's setup script runs:

    curl -fsSL -m 20 --retry 3 https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook/install.py | python3 -I - || true

Only what this file put there is ever changed: `~/.claude/juku-kit.json` lists it. A setting or
helper the person made is left alone, and a repository's own wins over these. It never stops a
start: a piece that fails is named and skipped. Off: "on": false in limits.json, and the next
install takes everything out. Now, on one machine: `python3 install.py --remove`.
"""
import hashlib
import json
import os
import sys
import tempfile
import urllib.request

URL = os.environ.get("JUKU_SIZE_HOOK_URL", "https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook")
SETTINGS = {"autoCompactWindow": 400000, "bashOutputMaxChars": 12000}
HELPERS = ("scout", "maker", "walker", "general-purpose")  # the last takes the place of the built-in one, which runs on the lead's model, the dearest
LIVE = ("hook.py", "limits.json", "trim.py", "compact.md", "method.md")  # run.sh fetches these again while a session runs
EVENTS = (("PreToolUse", "Bash", ""), ("PostToolUse", None, ""), ("UserPromptSubmit", None, ""), ("PreCompact", None, ""),
          ("SessionStart", "startup|clear|compact", ""),
          ("PostToolUse", "mcp__.*", " trim.py"))


def fetch(name):
    with urllib.request.urlopen(f"{URL}/{name}", timeout=20) as r:
        return r.read()


def write(path, body):
    """Whole or not at all, so a start never meets half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd, "wb") as f:
        f.write(body)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def without_ours(hooks):
    """The hooks with every size hook taken out, the old blocking one included."""
    left = {}
    for event, groups in hooks.items():
        kept = []
        for g in groups:
            theirs = [h for h in g.get("hooks", [])
                      if "size.py" not in h.get("command", "") and "size-hook" not in h.get("command", "")]
            if theirs:
                kept.append({**g, "hooks": theirs})
        if kept:
            left[event] = kept
    return left


def install(home, on):
    """Puts the kit in, or takes it out. Returns what was skipped."""
    faults = []
    claude = os.path.join(home, ".claude")
    settings_at, stamp_at, loader = (os.path.join(claude, n) for n in ("settings.json", "juku-kit.json", "size-hook.sh"))
    s, stamp = read_json(settings_at), read_json(stamp_at)  # a settings file that cannot be read stops here, untouched
    ours, helpers = stamp.get("settings", {}), stamp.get("helpers", {})

    hooks = without_ours(s.pop("hooks", None) or {})
    if on:
        write(loader, fetch("run.sh"))
        for name in LIVE:
            try:
                write(os.path.join(home, ".cache/juku-size-hook", name), fetch(name))
            except Exception as e:
                faults.append(f"{name}: {e!r}")
        for event, matcher, arg in EVENTS:
            group = {"hooks": [{"type": "command", "command": f'bash "{loader}"{arg} || true', "timeout": 20}]}
            hooks.setdefault(event, []).append({"matcher": matcher, **group} if matcher else group)
    if hooks:
        s["hooks"] = hooks

    for key, value in SETTINGS.items():
        if key in s and s[key] != ours.get(key):
            ours.pop(key, None)  # the person's own
        elif on:
            s[key] = ours[key] = value
        else:
            s.pop(key, None)
            ours.pop(key, None)

    for name in HELPERS:
        path = os.path.join(claude, "agents", name + ".md")
        try:
            now = None
            if os.path.exists(path):
                with open(path, "rb") as f:
                    now = hashlib.sha256(f.read()).hexdigest()
            if now and now != helpers.get(name):
                helpers.pop(name, None)  # the person's own
            elif on:
                body = fetch(f"agents/{name}.md")
                write(path, body)
                helpers[name] = hashlib.sha256(body).hexdigest()
            elif now:
                os.remove(path)
                helpers.pop(name, None)
        except Exception as e:
            faults.append(f"{name}: {e!r}")

    write(settings_at, (json.dumps(s, indent=2) + "\n").encode())
    write(stamp_at, (json.dumps({"settings": ours, "helpers": helpers}, indent=2) + "\n").encode())
    return faults


def main():
    on = "--remove" not in sys.argv and bool(json.loads(fetch("limits.json")).get("on"))
    faults = install(os.path.expanduser("~"), on)
    print("juku kit " + ("installed" if on else "taken out") + "".join(f"; skipped {f}" for f in faults))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never stop a start
        print(f"juku kit not installed: {e!r}", file=sys.stderr)
