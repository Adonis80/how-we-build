"""Offline paired test. Pass the protected product checkout and a captured gather/read directory."""
import json
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
packet = runpy.run_path(str(here / 'packet.py'))
product, capture = map(Path, sys.argv[1:])
sources = {p: ((here.parent if p == 'HOW-WE-BUILD.md' else product) / p).read_bytes()
           for p in packet['PINS']}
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
