"""A connector's result over 20,000 characters goes to a file; the session gets its start, its end and the file's path.
It never blocks a call, and if it breaks the result arrives whole. Off: "trim": false in limits.json. Test: python3 trim.py --selftest"""
import json, os, sys, tempfile
MOST, HEAD, TAIL = 20000, 6000, 1500

def trim(out, folder):
    blocks = out if isinstance(out, list) else out.get("content") if isinstance(out, dict) else None
    texts = [b["text"] for b in blocks if isinstance(b, dict) and b.get("type") == "text"] if isinstance(blocks, list) else [out] if isinstance(out, str) else []
    whole = "\n".join(texts)
    if len(whole) <= MOST:
        return None
    os.makedirs(folder, mode=0o700, exist_ok=True)
    fd, path = tempfile.mkstemp(suffix=".txt", dir=folder)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(whole)
    short = f"{whole[:HEAD]}\n[... {len(whole) - HEAD - TAIL:,} characters left out. All of it: {path}. Search it, or send scout. ...]\n{whole[-TAIL:]}"
    if isinstance(out, str):
        return short
    new = [{"type": "text", "text": short}] + [b for b in blocks if not (isinstance(b, dict) and b.get("type") == "text")]
    return new if isinstance(out, list) else {**out, "content": new}

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        d = tempfile.mkdtemp(); big = "<a>" + "x" * 99000 + "</a>"
        for shape in (big, [{"type": "text", "text": big}, {"type": "image"}], {"content": [{"type": "text", "text": big}]}):
            r = trim(shape, d); assert type(r) is type(shape) and len(json.dumps(r)) < 8000 and "</a>" in json.dumps(r)
        assert trim("small", d) is None and trim({"odd": 1}, d) is None and trim(None, d) is None
        assert all(open(os.path.join(d, f)).read() == big for f in os.listdir(d)) and len(os.listdir(d)) == 3
        print("trim: ok"); sys.exit(0)
    try:
        call = json.load(sys.stdin)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "limits.json"), encoding="utf-8") as f:
            limits = json.load(f)
        # A repository that carries its own trimmer keeps it; two would each save the result.
        own = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or "/nowhere", ".claude/hooks/trim.py")
        if not limits.get("on") or not limits.get("trim", True) or os.path.exists(own):
            sys.exit(0)
        r = trim(call.get("tool_response"), os.path.join(tempfile.gettempdir(), "long-results"))
        if r is not None:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": r}}))
    except Exception as e:
        print(f"trim skipped: {e!r}", file=sys.stderr)
