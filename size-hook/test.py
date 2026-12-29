#!/usr/bin/env python3
"""A few seconds' test of hook.py on made-up sizes. Runs after a push to main."""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("hook", os.path.join(here, "hook.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
limits = json.load(open(os.path.join(here, "limits.json"), encoding="utf-8"))
assert isinstance(limits["on"], bool)
for name, v in limits["models"].items():
    assert 0 < v["warn_at"] < v["usable"], name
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
print("size hook: ok")
