"""Offline paired test. Pass the protected product checkout and a captured gather/read directory."""
import json
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
packet = runpy.run_path(str(here / 'packet.py'))
product, capture = map(Path, sys.argv[1:])
sources = {p: ((here.parent if p == 'HOW-WE-BUILD.md' else product) / p).read_bytes()
           for p in ('HOW-WE-BUILD.md', *packet['HEMZ'][0])}
config, expected = packet['brief'](sources)
system = (capture / 'system.txt').read_bytes()
user = (capture / 'prompt.txt').read_bytes()
rules = [rule.encode() for groups in config['rules'].values()
         for lines in groups.values() for rule in lines]


def check(rendered):
    if not rendered.startswith(expected) or any(rendered.count(r) != 1 for r in rules):
        raise ValueError('missing or altered protected blocker')
    if any(sources[p] in rendered for p in ('HOW-WE-BUILD.md', 'AGENTS.md')):
        raise ValueError('whole rule page')


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise RuntimeError('negative case passed')


check(system)
for rule in rules:
    rejected(check, system.replace(rule, b'', 1))
for name in sources:
    rejected(packet['brief'], {**sources, name: sources[name] + b'X'})
print('PASS protected clauses, single deletions caught:', len(rules), 'source drift caught:', len(sources))

# Compare with actual Git objects, not text from the proposed head's instructions.
import subprocess
required = (capture / 'required.txt').read_bytes().split(b'\0')[:-1]
for name in required:
    content = subprocess.check_output(['git', '-C', capture / 'product', 'show',
                                       'refs/remotes/pr/head:' + name.decode()])
    if user.count(b'\n===== ' + name + b' =====\n' + content) != 1:
        raise ValueError('missing, partial or duplicate required evidence')

pick = packet['evidence']
code = 'x/pricing.mjs'
test = 'x/x.test.mjs'
contract = 'x/socket.md'
paths = {code, test, contract}
args = (config, {}, 'B999', None)
if pick([code], paths, paths, *args) != sorted([test, contract]):
    raise ValueError('unchanged partners')
for missing in [contract, test]:
    rejected(pick, [code], paths, paths - {missing}, *args)
    rejected(pick, [code], paths - {missing}, paths - {missing}, *args)
rejected(pick, [code, 'outside/orphan.js'], paths, paths, *args)
rejected(pick, ['app/foreign.js'], {'goals/B123.md'}, {'goals/B123.md','hosting/test-b123-money.mjs'},
         config, {}, 'B123', lambda p: b'Only `app/other.js`')
print('PASS required head blobs:', len(required), 'missing, deleted, unrelated and mixed cases refused: 6')

# Recompute each source selection from the actual diff. A missing or truncated
# page must not pass merely because the test and contract are present.
diff = (capture / 'diff.txt').read_bytes()
pages = (capture / 'pages.txt').read_bytes()
if diff not in user or pages not in user or len(pages) > packet['LIMIT']:
    raise ValueError('packet framing, mandatory diff or page limit')
for name in (capture / 'reserved.txt').read_bytes().split(b'\0')[:-1]:
    if name in required or name.decode() in config['review_context']['defer']:
        continue
    rev = 'refs/remotes/pr/head:' + name.decode()
    raw = subprocess.run(['git', '-C', capture / 'product', 'show', rev], capture_output=True)
    if raw.returncode:  # deletions are in the diff
        if b'deleted file mode' not in diff:
            raise ValueError('missing changed source')
        continue
    piece = raw.stdout
    if len(piece) > 40000 or name in (b'PRODUCT.md', b'roadmap.json'):
        cmd = [sys.executable, '-IB', str(here.parent / 'model-registry/context.py'), 'part',
               name.decode(), str(capture / 'diff.txt')]
        body = subprocess.run(cmd, input=piece, capture_output=True)
        if body.returncode == 0 and body.stdout.strip():
            piece = body.stdout
    if not piece or piece not in pages:
        raise ValueError('changed source context missing')
print('PASS changed context and diff present within page limit')
