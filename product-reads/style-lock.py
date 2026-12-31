#!/usr/bin/env python3
"""The style lock: what a machine can hold of the look (library/juku-style.md).

  style-lock.py build PATH...   a product's screens: words no smaller than 12px
                                (rule 2, "the rest 12 to 14")
  style-lock.py kit [ROOT]      the kit: library/juku-style.css loads nothing from
                                outside, and every value table (b) of
                                library/juku-style.md names is in it
  style-lock.py --selftest

`build` reads each stylesheet, page and script under PATH, skipping node_modules,
.git, build output and a `*-library/` folder (pictures, never the build). It reads
px and rem sizes in font-size, font, fontSize and a size token (--fs-..., --...-t-...).
A size a script works out, or an svg's own units, is for the person looking.
Exit 0 passes; 1 names each fault.

It once failed every box and border round content (his ruling of 5 November 2026);
his ten rules of 31 December 2026 replaced that look.
"""
import os
import re
import sys

EXTS = (".css", ".scss", ".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".js", ".mjs", ".cjs", ".ts")
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "out", ".next", ".svelte-kit", "coverage"}
SMALLEST = 12
LENGTH = r"(\d*\.?\d+)(px|rem)\b"
SIZES = re.compile(
    r"font-size['\"]?\s*:\s*['\"]?" + LENGTH +
    r"|fontSize['\"]?\s*[:=]\s*['\"`]" + LENGTH +
    r"|(?<![\w-])font['\"]?\s*:\s*['\"]?[^;{}'\"\n]*?(?<![\w.(])" + LENGTH +
    r"|--(?:fs|[\w-]*-t)-[\w-]+\s*:\s*" + LENGTH)
VALUE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\d*\.?\d+(?:px|ms)\b|cubic-bezier\([^)]*\)")


def blank_comments(text):
    """Comments become spaces of the same length, so line numbers hold."""
    return re.sub(r"/\*.*?\*/|<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def lock(text, name):
    faults = []
    bare = blank_comments(text)
    for m in SIZES.finditer(bare):
        number, unit = [g for g in m.groups() if g][:2]
        px = float(number) * (16 if unit == "rem" else 1)
        if 0 < px < SMALLEST:
            line = bare.count("\n", 0, m.start()) + 1
            faults.append(f"{name}:{line}: words at {number}{unit}; nothing is smaller than {SMALLEST}px (library/juku-style.md, rule 2)")
    return faults


def build(paths):
    faults, seen = [], 0
    for path in paths:
        files = [path] if os.path.isfile(path) else [
            os.path.join(d, f) for d, dirs, fs in os.walk(path)
            if not dirs.__setitem__(slice(None), [x for x in dirs if x not in SKIP_DIRS and not x.endswith("-library")])
            for f in fs]
        for f in sorted(files):
            if f.lower().endswith(EXTS):
                seen += 1
                with open(f, encoding="utf-8", errors="replace") as fh:
                    faults += lock(fh.read(), f)
    return faults, seen


def kit(page, sheet):
    faults = []
    bare = blank_comments(sheet)
    if re.search(r"@import\b", bare, re.I):
        faults.append("library/juku-style.css: an @import; the kit loads nothing from outside")
    for u in re.findall(r"url\(\s*['\"]?([^)'\"]*)", bare, re.I):
        if not u.startswith(("data:", "#")):
            faults.append(f"library/juku-style.css: url({u}); the kit loads nothing from outside")
    faults += lock(sheet, "library/juku-style.css")
    if "## (b) The parts" not in page or "## (c)" not in page:
        return faults + ["library/juku-style.md: no '## (b) The parts' table before '## (c)'"]
    table = page.split("## (b) The parts", 1)[1].split("## (c)", 1)[0]
    held = {re.sub(r"\s", "", v.lower()) for v in VALUE.findall(bare)}
    classes = set(re.findall(r"\.(j-[\w-]+)", bare))
    rows = [r.split("|") for r in table.splitlines() if r.startswith("| ") and r.count("|") >= 4][1:]
    for cells in rows:
        part = cells[1].strip()
        for v in VALUE.findall(cells[2]):
            if re.sub(r"\s", "", v.lower()) not in held:
                faults.append(f"library/juku-style.md: table (b), '{part}' names {v}, which library/juku-style.css does not hold")
        for c in re.findall(r"\.(j-[\w-]+)", cells[3]):
            if c not in classes:
                faults.append(f"library/juku-style.md: table (b), '{part}' names .{c}, which library/juku-style.css does not hold")
    if not rows:
        faults.append("library/juku-style.md: table (b) has no rows")
    return faults


def selftest():
    bad = 0

    def expect(label, faults, n):
        nonlocal bad
        if len(faults) != n:
            bad += 1
            print(f"FAIL selftest: {label}: expected {n}, got {len(faults)}: {faults}")

    expect("small words", lock(".a{font-size:11.5px}", "a.css"), 1)
    expect("small words in rem", lock(".a{font-size:.7rem}", "a.css"), 1)
    expect("small words in the shorthand", lock(".a{font:600 11px/17px Inter}", "a.css"), 1)
    expect("small words from a script", lock("el.style.fontSize='10px'; x={fontSize:\"11px\"}", "a.js"), 2)
    expect("a small size token", lock(":root{--fs-label:11px;--j-t-label:11px}", "a.css"), 2)
    expect("the kit's sizes", lock(".a{font-size:12px}.b{font:400 14px/1.45 Inter}.c{font-size:1rem}", "a.css"), 0)
    expect("hidden words", lock(".a{font-size:0px}", "a.css"), 0)
    expect("a small gap, a tight line", lock(".a{gap:6px;font:400 var(--x)/1.2 Inter;padding:4px}", "a.css"), 0)
    expect("a comment", lock("/* font-size:9px */", "a.css"), 0)
    expect("cards and borders pass now", lock(".card{border:1px solid;background:#141414}", "a.css"), 0)
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "library")
    p = open(os.path.join(root, "juku-style.md"), encoding="utf-8").read()
    s = open(os.path.join(root, "juku-style.css"), encoding="utf-8").read()
    expect("the kit", kit(p, s), 0)
    expect("an import", kit(p, s + "\n@import 'x.css';"), 1)
    expect("an outside picture", kit(p, s + "\n.x{background:url(https://x.y/z.png)}"), 1)
    expect("a table value off the sheet", kit(p.replace("| 66px tall", "| 67px tall", 1), s), 1)
    expect("a table class off the sheet", kit(p.replace("`.j-row`", "`.j-rowe`", 1), s), 1)
    print("selftest ok" if not bad else f"selftest: {bad} failed")
    return 1 if bad else 0


def main(argv):
    if argv[1:] == ["--selftest"]:
        return selftest()
    if len(argv) >= 3 and argv[1] == "build":
        faults, seen = build(argv[2:])
        if seen == 0:
            faults.append("no stylesheet, page or script found under " + " ".join(argv[2:]))
    elif len(argv) in (2, 3) and argv[1] == "kit":
        root = argv[2] if len(argv) == 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        try:
            page = open(os.path.join(root, "library", "juku-style.md"), encoding="utf-8").read()
            sheet = open(os.path.join(root, "library", "juku-style.css"), encoding="utf-8").read()
        except OSError as e:
            print(f"FAIL: the kit is not whole: {e}")
            return 1
        faults = kit(page, sheet)
    else:
        print(__doc__)
        return 2
    for f in faults:
        print("FAIL:", f)
    if not faults:
        print("ok")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
