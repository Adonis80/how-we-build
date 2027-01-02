#!/usr/bin/env python3
"""Says the method at a start and after each shortening (method.md), says what to keep before one
(compact.md), tells a session how much it holds with each message and as it grows, and warns one that is
filling up. It holds a builder to *build, push, then check*: a wide run of tests is turned away while the
feature lies unpushed, and a finished feature that is not pushed is called out (pace, below). Nothing else
is ever blocked, and it exits 0 whatever happens.

Limits and the off switch ("on": false) are in limits.json beside this file.
A push to main reaches every session within about 15 minutes, new ones included.
"""
import json
import os
import re
import subprocess
import sys
import time

STEP = 5  # say the size again, and after the first warning warn again, each time this % of the window fills


def newest_turn(path):
    """(model, tokens) from the newest main-thread reply, or None when memory was shortened since."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - 4_000_000))
        lines = f.read().splitlines()
    for line in reversed(lines):
        if b'"usage"' not in line and b'"compact_boundary"' not in line:
            continue
        try:
            d = json.loads(line)
            if d.get("type") == "system" and d.get("subtype") == "compact_boundary":
                return None  # the figure before a shortening is no longer true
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


def reading(limits, model, used, seen, asked):
    """The size in one line, with each message (`asked`) and each STEP it moves between, or None.
    Every reply to him ends with this figure, and a session cannot see its own size any other way."""
    limit = limits["models"].get(re.sub(r"(\[.*\]|-\d{8})+$", "", model))
    if not limit or not asked and abs(used - seen.get("read", 0)) * 100 < limit["usable"] * STEP:
        return None
    seen["read"] = used
    return f"Context now: {used:,} of {limit['usable']:,} tokens. Use this figure, the newest one said, in the line that ends a reply."


TEST = re.compile(r"[\w./-]*\btests?[\w*?-]*\.(?:mjs|cjs|js|ts|py|sh)\b")
RUNS = re.compile(r"\b(?:node|python3?|bash|sh|npx|npm|t\.sh)\b")
FEW = 3  # named tests of what was just changed; more than that is a suite


def wide(command):
    """Is this a run of many tests at once? Reading, listing or searching them is not."""
    names, parts = set(), [p for p in re.split(r"[;\n]|&&|\|\|", command)]
    for p in parts:
        found = set(TEST.findall(p))
        loop = re.search(r"\bfor\s+\w+\s+in\b|\bxargs\b|\bfind\b", p)
        if re.search(r"\bnpm (?:run )?test\b", p):
            return True
        if found and (loop or RUNS.search(p) and not re.match(r"\s*(?:cat|grep|ls|sed|head|tail|wc|git)\b", p)):
            names |= found
    runs = RUNS.search(command)
    return bool(runs) and (len(names) > FEW or any(re.search(r"[*?]", n) for n in names))


def unsent(cwd, command):
    """Minutes since the oldest finished piece that is not pushed: 0 when only edits are, None when nothing is.
    Only where builders share one branch, which is a repository with publish.sh at its root."""
    for at in [cwd] + re.findall(r"\bcd\s+([^\s;&|]+)", command or "")[:1]:
        git = lambda *a: subprocess.run(["git", "-C", at, *a], text=True, capture_output=True, timeout=5).stdout.strip()
        root = git("rev-parse", "--show-toplevel") if at and os.path.isdir(at) else ""
        if root and os.path.exists(os.path.join(root, "publish.sh")):
            # A cloud session may stand on no branch and follow none, so: what no branch of the remote is known to hold.
            made = git("log", "--format=%ct", "HEAD", "--not", "--remotes").split() if git("for-each-ref", "--count=1", "refs/remotes") else []
            if made and git("rev-parse", "HEAD") not in git("ls-remote", "--heads", "origin"):
                return max(0, int(time.time()) - int(made[-1])) // 60
            return 0 if git("status", "--porcelain", "-uno") else None
    return None


def pace(event, call, seen):
    """('deny' or 'say', the words), or None."""
    command = str((call.get("tool_input") or {}).get("command", ""))
    if event == "PreToolUse":
        if wide(command) and unsent(call.get("cwd"), command) is not None:
            return "deny", ("Build, push, then check (HOW-WE-BUILD.md, The loop). This feature is not pushed yet, so the suites wait: "
                            "use its main thing once, run at most three named tests of what you changed, push, and run publish.sh in the "
                            "background. Then a helper runs the whole batch while you build the next feature; a helper is not stopped here.")
        return None
    if event != "PostToolUse" or call.get("tool_name") != "Bash":
        return None
    late = unsent(call.get("cwd"), command)
    if not late or late < 3:
        seen.pop("late", None)
        return None
    if late - seen.get("late", -5) < 5:
        return None
    seen["late"] = late
    return "say", (f"Built {late} minutes ago and still only on this machine. Push it now and run publish.sh in the background. What you are "
                   "still proving or mending goes on the list for the one batch after it is up: the preview holds no real customer, so a "
                   "fault found there harms nobody. Only a live database, real customers' details or spending waits for a reading first.")


def refresh(stamp, now):
    """A cloud machine may start from a snapshot up to two days old, installer and all. When what is
    here was not put in within the hour, the installer on main runs again, behind the session.
    An installer from before the stamp existed left only its loader, size-hook.sh, so that is looked for too."""
    for mark in (stamp, os.path.join(os.path.dirname(stamp), "size-hook.sh")):
        if os.path.exists(mark):
            if now - os.path.getmtime(mark) < 3600:
                return False
            break
    else:
        return False  # not a machine the installer set up
    url = os.environ.get("JUKU_SIZE_HOOK_URL", "https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook")
    subprocess.Popen(["bash", "-c", 'curl -fsSL -m 20 "$0/install.py" | python3 -I -', url], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def method(here):
    """The words every session works by. An older installed loader never fetches them, so they are fetched here."""
    path = os.path.join(here, "method.md")
    if not os.path.exists(path):
        url = os.environ.get("JUKU_SIZE_HOOK_URL", "https://raw.githubusercontent.com/Adonis80/how-we-build/main/size-hook")
        subprocess.run(["curl", "-fsSL", "-m", "5", url + "/method.md", "-o", path + ".new"], check=True, capture_output=True)
        os.replace(path + ".new", path)
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "limits.json"), encoding="utf-8") as f:
        limits = json.load(f)
    call = json.load(sys.stdin)
    if not limits.get("on") or call.get("agent_id"):
        return
    event, stamp = call["hook_event_name"], os.path.expanduser("~/.claude/juku-kit.json")
    state = os.path.join(here, "seen-" + re.sub(r"\W", "", str(call.get("session_id"))) + ".json")
    try:
        with open(state, encoding="utf-8") as f:
            seen = json.load(f)
    except (OSError, ValueError):
        seen = {}
    before, notes, shown = dict(seen), [], None
    if event == "PreToolUse":
        said = pace(event, call, seen)
        if said:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "permissionDecision": said[0], "permissionDecisionReason": said[1]}}))
        return
    # Printed at a start or after a shortening, it is said to the session; before a shortening, to the summary.
    if event == "SessionStart":
        if call.get("source") == "startup":
            refresh(stamp, time.time())
        print(method(here))
        seen["said"] = True
    elif event == "PreCompact":
        seen["said"] = False  # the shortening forgets the words
        with open(os.path.join(here, "compact.md"), encoding="utf-8") as f:
            print(f.read().strip())
    else:
        # A machine from an older snapshot has no start hook: its words come with the first message instead.
        if not seen.get("said"):
            if "said" not in seen:
                refresh(stamp, time.time())
            seen["said"] = True  # once, even if it fails: a missing page must not be fetched at every step
            try:
                notes.append(method(here))
            except Exception as e:
                print(f"size hook, no method: {e!r}", file=sys.stderr)
        turn = newest_turn(call["transcript_path"]) if os.path.exists(call["transcript_path"]) else None
        shown = warning(limits, *turn, seen) if turn else None
        said = reading(limits, *turn, seen, event == "UserPromptSubmit") if turn else None
        if shown or said:
            notes.append(shown or said)  # the warning carries the size too
        try:
            slow = pace(event, call, seen)
        except Exception as e:
            slow = print(f"size hook, no pace: {e!r}", file=sys.stderr)
        if slow:
            notes.append(slow[1])
    if seen != before:
        with open(state, "w", encoding="utf-8") as f:
            json.dump(seen, f)
    if notes:
        print(json.dumps({**({"systemMessage": shown} if shown else {}), "hookSpecificOutput": {
            "hookEventName": event, "additionalContext": "\n\n".join(notes)}}))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a broken hook must never stop work
        print(f"size hook skipped: {e!r}", file=sys.stderr)
    sys.exit(0)
