#!/usr/bin/env python3
"""A few seconds' test of the kit: hook.py on made-up sizes, the trimmer, and install.py in an
empty home, a person's own home, twice over, off and on. Run it before a push; main runs it after."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("hook", os.path.join(here, "hook.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
limits = json.load(open(os.path.join(here, "limits.json"), encoding="utf-8"))
assert isinstance(limits["on"], bool)
for name, v in limits["models"].items():
    assert 0 < v["warn_at"] < limits["shortens_at"] < v["usable"], name  # it speaks before the shortening
    seen = {}
    say = lambda used, model=name: hook.warning(limits, model, used, seen)
    step = v["usable"] * hook.STEP // 100 + 1
    assert say(v["warn_at"] - 1) is None, name
    assert say(v["warn_at"]), name
    assert say(v["warn_at"] + 10) is None, name
    assert say(v["warn_at"] + step, name + "[1m]"), name
    assert say(1000) is None and say(v["warn_at"]), name  # after a compaction
seen = {}
assert "no limit" in hook.warning(limits, "claude-new-9", 10, seen)
assert hook.warning(limits, "claude-new-9", 20, seen) is None
seen = {}
read = lambda used, asked=False, model="claude-opus-5-6[1m]": hook.reading(limits, model, used, seen, asked)
assert "153,421 of 400,000" in read(153421, True)  # below the warning it was silent, and the session could not say its size
assert read(153500) is None and "153,500" in read(153500, True) and "174,000" in read(174000)
assert "90,000" in read(90000)  # after a shortening
assert read(10, True, "claude-new-9") is None
with tempfile.TemporaryDirectory() as d:  # the newest reply is read, never one from before a shortening
    path = os.path.join(d, "t.jsonl")
    reply = {"type": "assistant", "message": {"model": "claude-opus-5-6", "usage": {"input_tokens": 2, "cache_read_input_tokens": 300000, "output_tokens": 5}}}
    cut = {"type": "system", "subtype": "compact_boundary"}
    quoted = {"type": "user", "message": {"content": json.dumps(cut)}}  # a session reading another's log
    for lines, want in (([reply, quoted], ("claude-opus-5-6", 300007)), ([reply, cut], None), ([cut, reply], ("claude-opus-5-6", 300007))):
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(map(json.dumps, lines)))
        assert hook.newest_turn(path) == want, lines
print("size hook: ok")

many = "cd /w; ls a/test-*.mjs b/test-keep.cjs | sort -u | xargs -P5 -I{} sh -c 'node {} || echo RED'"  # the run of 2 January 2027
assert hook.wide(many) and hook.wide("for t in test-a.mjs test-b.mjs test-c.mjs test-d.mjs; do node $t; done") and hook.wide("npm test")
assert hook.wide("node test-a.mjs; node test-b.mjs; node test-c.mjs & node test-d.mjs")
for fine in ("node x/test-keep.cjs", "node test-a.mjs && node test-b.mjs", "ls x/test-*.mjs; node build.mjs", "grep -rn day hosting/test-*.mjs | head; node build.mjs",
             "git add -A; git commit -m 'tests'; git push", "node preview-site/night-day.mjs --only phone"):
    assert not hook.wide(fine), fine
with tempfile.TemporaryDirectory() as d:  # a builder's branch, its remote, and a feature that lies there
    git = lambda *a, at=d + "/w", when=None: subprocess.run(["git", "-C", at, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True,
                                                           env={**os.environ, **({"GIT_COMMITTER_DATE": when} if when else {})})
    subprocess.run(["git", "init", "-q", "--bare", d + "/r"], check=True)
    subprocess.run(["git", "init", "-q", "-b", "one", d + "/w"], check=True)
    at = d + "/w/"
    open(at + "a", "w").write("1")
    git("add", "a"); git("commit", "-qm", "a"); git("remote", "add", "origin", d + "/r"); git("push", "-q", "origin", "one"); git("checkout", "-q", "--detach")  # as a cloud session starts
    ask = lambda event, command, seen: hook.pace(event, {"cwd": at, "tool_name": "Bash", "tool_input": {"command": command}}, seen)
    open(at + "a", "w").write("2")
    assert ask("PreToolUse", many, {}) is None  # not a builders' repository
    open(at + "publish.sh", "w").write("")
    git("add", "publish.sh"); git("commit", "-qm", "b", when=f"{int(hook.time.time()) - 540} +0000")
    seen = {}
    assert ask("PreToolUse", many, seen)[0] == "deny" and ask("PreToolUse", "node test-a.mjs", seen) is None
    assert "Built 9 minutes ago" in ask("PostToolUse", "ls", seen)[1] and ask("PostToolUse", "ls", seen) is None  # once, then every five minutes
    git("commit", "-qam", "c"); git("config", "--unset-all", "remote.origin.fetch"); git("push", "-q", "origin", "HEAD:one")  # the machine is not told the push went
    assert ask("PostToolUse", "ls", seen) is None and ask("PreToolUse", many, seen) is None and not seen  # pushed: the batch may run
print("build, push, then check: ok")

KEEP, WORDS = "Keep, in this order", "**How a session works here**"
with tempfile.TemporaryDirectory() as home:  # a machine from before the words existed: no start hook, no method.md
    at = os.path.join(home, "kit")
    os.mkdir(at)
    for f in ("hook.py", "limits.json", "compact.md"):
        shutil.copy(os.path.join(here, f), at)

    def say(event, session="old", source=None):
        out = subprocess.run([sys.executable, "-I", os.path.join(at, "hook.py")], text=True, capture_output=True,
                             env={**os.environ, "HOME": home, "JUKU_SIZE_HOOK_URL": "file://" + here},
                             input=json.dumps({"hook_event_name": event, "session_id": session, "source": source, "transcript_path": "/nowhere"}))
        assert out.returncode == 0 and not out.stderr and len(out.stdout) < 10000, (event, out.stderr)  # the platform's cap
        return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"] if out.stdout.startswith("{") else out.stdout

    assert say("UserPromptSubmit").startswith(WORDS) and say("UserPromptSubmit") == say("PostToolUse") == ""
    assert say("PreCompact").startswith(KEEP) and say("PostToolUse").startswith(WORDS) and say("UserPromptSubmit") == ""
    # a machine with the start hook hears them there, and not twice
    assert say("SessionStart", "new", "startup").startswith(WORDS) and say("UserPromptSubmit", "new") == ""
    assert say("PreCompact", "new").startswith(KEEP) and say("SessionStart", "new", "compact").startswith(WORDS) and say("PostToolUse", "new") == ""
with open(os.path.join(here, "..", "DEFAULTS.md"), encoding="utf-8") as f:  # the names said are the names approved
    names = re.findall(r"^\| \d+ \| \*\*(.+?)\*\*", f.read(), re.M)
with open(os.path.join(here, "method.md"), encoding="utf-8") as f:
    method = f.read()
for i, name in enumerate(names, 1):
    assert f"{i} {name}".lower() in method.lower(), f"method.md does not name default {i}, {name}"
assert len(names) == 13

subprocess.run([sys.executable, "-I", os.path.join(here, "trim.py"), "--selftest"], check=True)

spec = importlib.util.spec_from_file_location("install", os.path.join(here, "install.py"))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


def local(name):
    with open(os.path.join(here, name), "rb") as f:
        return f.read()


def settings(home, new=None):
    path = os.path.join(home, ".claude/settings.json")
    if new is not None:
        kit.write(path, json.dumps(new).encode())
    with open(path, encoding="utf-8") as f:
        return json.load(f)


with tempfile.TemporaryDirectory() as home:  # only a stale kit is put in again, and only where there is one
    os.environ["JUKU_SIZE_HOOK_URL"] = "file:///nowhere"
    stamp = os.path.join(home, "juku-kit.json")
    assert hook.refresh(stamp, 1e10) is False
    kit.write(stamp, b"{}")
    at = os.path.getmtime(stamp)
    assert hook.refresh(stamp, at + 60) is False and hook.refresh(stamp, at + 7200) is True
    os.remove(stamp)  # a machine from before the stamp: the loader alone says the installer was here
    kit.write(os.path.join(home, "size-hook.sh"), b"")
    assert hook.refresh(stamp, at + 7200) is True and hook.refresh(stamp, at + 60) is False

kit.fetch = local
for name in kit.LIVE:  # the loader fetches the same list
    assert name in local("run.sh").decode(), name
with tempfile.TemporaryDirectory() as home:  # an empty machine, installed twice
    for _ in range(2):
        assert kit.install(home, True) == []
        s = settings(home)
        assert s["autoCompactWindow"] == 400000 and s["bashOutputMaxChars"] == 12000
        assert [len(s["hooks"][e]) for e in ("PostToolUse", "UserPromptSubmit", "PreCompact", "SessionStart")] == [2, 1, 1, 1]
        assert sorted(os.listdir(os.path.join(home, ".claude/agents"))) == ["general-purpose.md", "maker.md", "scout.md", "walker.md"]
    assert kit.install(home, False) == [] and settings(home) == {} and os.listdir(os.path.join(home, ".claude/agents")) == []
with tempfile.TemporaryDirectory() as home:  # a person's own settings and helper stay theirs, on and off
    mine = {"model": "opus", "autoCompactWindow": 900000, "hooks": {
        "Stop": [{"hooks": [{"type": "command", "command": "say done"}]}],
        "PreToolUse": [{"hooks": [{"type": "command", "command": "python3 .claude/size.py"}]}]}}
    settings(home, mine)
    own = os.path.join(home, ".claude/agents/scout.md")
    kit.write(own, b"my scout")
    kit.install(home, True)
    s = settings(home)
    assert s["model"] == "opus" and s["autoCompactWindow"] == 900000 and s["hooks"]["Stop"] and "size.py" not in json.dumps(s["hooks"]) and len(s["hooks"]["PreToolUse"]) == 1
    assert open(own).read() == "my scout"
    kit.install(home, False)
    assert settings(home) == {"model": "opus", "autoCompactWindow": 900000, "hooks": {"Stop": mine["hooks"]["Stop"]}}
    assert open(own).read() == "my scout"
with tempfile.TemporaryDirectory() as home:  # a helper that will not come is skipped, the rest go in
    def broken(name):
        if name == "agents/maker.md":
            raise OSError("no network")
        return local(name)
    kit.fetch = broken
    assert len(kit.install(home, True)) == 1 and settings(home)["autoCompactWindow"] == 400000
    kit.write(os.path.join(home, ".claude/settings.json"), b"{ not json")  # an unreadable file is left as it is
    try:
        kit.install(home, True)
        raise SystemExit("an unreadable settings file was replaced")
    except ValueError:
        assert open(os.path.join(home, ".claude/settings.json")).read() == "{ not json"
print("install: ok")
