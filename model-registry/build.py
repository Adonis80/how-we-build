#!/usr/bin/env python3
"""Hands one piece of building to the model that holds a role (coder-fast), and writes the files it returns.

    build.py --brief BRIEF.md --into DIR --cap 0.15 [--read FILE ...] [--role coder-fast] [--log FILE]
    build.py --balance        what is left to spend; free

Nothing is sent unless the dearest this call could cost is inside --cap and inside what is left on both
the key and the account. One call, one model, no second try and no other model. It asks only for hosts
that keep nothing and train on nothing. It writes only inside DIR: what it writes is a draft that the
lead reads before it is kept. Never put a secret or a real customer in the brief or the files.
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import resolve  # noqa: E402

FORM = """You are the builder. The lead's brief follows, then the files you may read. Build exactly what the brief asks.
Return whole files only, each in this form and nothing else between them:
=== FILE: path/from/the/target/folder
(the file, whole)
=== END
Never shorten a file or leave a gap to fill in. After the last file, say in under 120 words what is done, what is
not, and anything in the brief you think is wrong."""
PART = re.compile(r"^=== FILE: (.+?)\n(.*?)^=== END[ \t]*$", re.M | re.S)


def files(text, into):
    """(path, body) of each whole file in the answer; a path that leaves the folder stops everything."""
    root, out = os.path.realpath(into), []
    for name, body in PART.findall(text):
        path = os.path.realpath(os.path.join(root, name.strip()))
        if not path.startswith(root + os.sep) or any(p.startswith(".") for p in os.path.relpath(path, root).split(os.sep)):
            raise SystemExit(f"refused: {name!r} is not a plain path inside {into}")
        out.append((path, body))
    return out


def room(chars, price, cap, left, most):
    """The answer's token limit that keeps the whole call inside the cap and the balance, or 0."""
    spare = min(cap, left) - chars / 2.5 * price["input"] / 1e6  # 2.5 characters a token: on the safe side
    return max(0, min(most, int(spare / (price["output"] / 1e6))))


def ask(base, path, body=None):
    head = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get("OPENROUTER_API_KEY", "set-by-the-proxy")}
    return urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode() if body else None, head), timeout=300)


def balance(base):
    key, account = (json.load(ask(base, p))["data"] for p in ("/key", "/credits"))
    account = account["total_credits"] - account["total_usage"]
    cap = key.get("limit_remaining")
    return account if cap is None else min(account, cap)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--brief"), a.add_argument("--into"), a.add_argument("--cap", type=float)
    a.add_argument("--read", nargs="*", default=[]), a.add_argument("--role", default="coder-fast"), a.add_argument("--log")
    a.add_argument("--balance", action="store_true")
    a = a.parse_args()
    reg = resolve.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry.json"))
    got = resolve.resolve(reg, a.role)
    if got["interface"] != "openai-compatible":
        raise SystemExit(f"{a.role} is not called this way")
    left = balance(got["base_url"])
    if a.balance:
        return print(f"${left:.2f} left to spend")
    if not (a.brief and a.into and a.cap):
        raise SystemExit("needs --brief, --into and --cap")
    model = reg["models"][got["model"]]
    text = FORM + "\n\n# The brief\n" + open(a.brief, encoding="utf-8").read()
    for name in a.read:
        text += f"\n\n# File to read: {name}\n" + open(name, encoding="utf-8").read()
    limit = room(len(text), model["price_usd_per_million"], a.cap, left, model["max_output_tokens"])
    if limit < 4000:
        raise SystemExit(f"not sent: ${left:.2f} left and a cap of ${a.cap:.2f} do not cover it")
    provider = {"data_collection": "deny", "zdr": True, "require_parameters": True,
                "max_price": {"prompt": model["price_usd_per_million"]["input"], "completion": model["price_usd_per_million"]["output"]}}
    body = {"model": got["model"], "max_tokens": limit, "stream": True, "usage": {"include": True}, "provider": provider,
            "messages": [{"role": "user", "content": text}]}
    if got.get("effort"):
        body["reasoning"] = {"effort": got["effort"]}
    said, usage, why, served = [], {}, None, None
    try:
        for line in ask(got["base_url"], "/chat/completions", body):
            if not line.startswith(b"data: {"):
                continue
            d = json.loads(line[6:])
            if d.get("error"):
                why = "error: " + str(d["error"].get("message"))[:300]
            served, usage = d.get("model") or served, d.get("usage") or usage
            for c in d.get("choices") or []:
                said.append((c.get("delta") or {}).get("content") or "")
                why = c.get("finish_reason") or why
    except OSError as e:
        why = f"cut off: {e!r}"
    said = "".join(said)
    done = files(said, a.into)
    for path, part in done:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(part)
    note = {"at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "role": a.role, "model": served,
            "brief": a.brief, "in": usage.get("prompt_tokens"), "out": usage.get("completion_tokens"), "usd": usage.get("cost"),
            "ended": why, "files": [os.path.relpath(p, os.path.realpath(a.into)) for p, _ in done]}
    if a.log:
        with open(a.log, "a", encoding="utf-8") as f:
            f.write(json.dumps(note) + "\n")
    print(json.dumps(note, indent=1))
    print(PART.sub("", said).strip()[-3000:])
    if why != "stop" or not done:
        raise SystemExit("not whole: only complete files were written. Read what came back before asking again")


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        assert [b for _, b in files("=== FILE: a/b.js\nx\n=== END\nsaid\n=== FILE: c.js\ncut", d)] == ["x\n"]
        for bad in ("../x", "/etc/x", ".git/x", "a/../../x"):
            try:
                files(f"=== FILE: {bad}\nx\n=== END", d)
            except SystemExit:
                continue
            raise AssertionError(bad)
    price = {"input": 0.3, "output": 1.2}
    assert room(100000, price, 0.15, 0.61, 900000) == int((0.15 - 0.012) / 1.2e-6)
    assert room(100000, price, 9, 0.02, 900000) < 7000 and room(100000, price, 9, 0.001, 900000) == 0
    print("build: ok")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()
