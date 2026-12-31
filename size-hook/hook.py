#!/usr/bin/env python3
"""Says the method at a start and after each shortening (method.md), says what to keep before one
(compact.md), and warns a session that is filling up. It never blocks: it only adds a note, and
exits 0 whatever happens.

Limits and the off switch ("on": false) are in limits.json beside this file.
A push to main reaches every session within about 15 minutes, new ones included.
"""
import json
import os
import re
import subprocess
import sys
import time

STEP = 5  # after the first warning, warn again each time this % of the window fills


def newest_turn(path):
    """(model, tokens) from the newest main-thread reply, or None."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 4_000_000))
        lines = f.read().splitlines()
    for line in reversed(lines):
        if b'"usage"' not in line:
            continue
        try:
            d = json.loads(line)
            if d.get("type") != "assistant" or d.get("isSidechain"):
                continue
            m = d["message"]
            u = m["usage"]
            used = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                               "cache_read_input_tokens", "output_tokens"))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if used and str(m.get("model", "")).startswith("claude"):
            return m["model"], used
    return None


def warning(limits, model, used, seen):
    """The note to show, or None. `seen` remembers what this session was told."""
    name = re.sub(r"(\[.*\]|-\d{8})+$", "", model)
    limit = limits["models"].get(name)
    if not limit:
        if seen.get("unknown") == name:
            return None
        seen["unknown"] = name
        return (f"Size hook: {name} has no limit in how-we-build size-hook/limits.json. "
                f"This session holds {used:,} tokens. Carry on, and add the model there.")
    usable, warn_at = limit["usable"], limit["warn_at"]
    band = -1 if used < warn_at else int((used - warn_at) * 100 / usable) // STEP
    told = seen.get(name, -1)
    seen[name] = band  # falls again after a compaction, so the next climb warns
    if band <= told:
        return None
    return (f"Size hook: {used:,} tokens held on {name}. This session's memory shortens itself at about "
            f"{limits['shortens_at']:,}, and it carries on in this chat. Now, in passing: write what is settled into the "
            "brief or pull request, with his latest words and what is next. Then carry on. Nothing is blocked, and this is no reason to hand over.")


def refresh(stamp, now):
    """A cloud machine may start from a snapshot up to two days old, installer and all. When what is
    here was not put in within the hour, the installer on main runs again, behind the session."""
    try:
        if now - os.path.getmtime(stamp) < 3600:
            return False
    except OSError:
        return False  # not a machine the installer set up
    url = os.environ.get("JUKU_SIZE_HOOK_URL", "https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook")
    subprocess.Popen(["bash", "-c", 'curl -fsSL -m 20 "$0/install.py" | python3 -I -', url], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "limits.json"), encoding="utf-8") as f:
        limits = json.load(f)
    call = json.load(sys.stdin)
    if not limits.get("on") or call.get("agent_id"):
        return
    # Printed at a start or after a shortening, it is said to the session; before a shortening, to the summary.
    words = {"SessionStart": "method.md", "PreCompact": "compact.md"}.get(call["hook_event_name"])
    if words:
        with open(os.path.join(here, words), encoding="utf-8") as f:
            print(f.read().strip())
        if call.get("source") == "startup":
            refresh(os.path.expanduser("~/.claude/juku-kit.json"), time.time())
        return
    turn = newest_turn(call["transcript_path"])
    if not turn:
        return
    state = os.path.join(here, "seen-" + re.sub(r"\W", "", str(call.get("session_id"))) + ".json")
    try:
        with open(state, encoding="utf-8") as f:
            seen = json.load(f)
    except (OSError, ValueError):
        seen = {}
    before = dict(seen)
    note = warning(limits, *turn, seen)
    if seen != before:
        with open(state, "w", encoding="utf-8") as f:
            json.dump(seen, f)
    if note:
        print(json.dumps({"systemMessage": note, "hookSpecificOutput": {
            "hookEventName": call["hook_event_name"], "additionalContext": note}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a broken hook must never stop work
        print(f"size hook skipped: {e!r}", file=sys.stderr)
    sys.exit(0)
