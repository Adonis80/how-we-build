"""Hemz first packet. Protected text only for instructions. Read head blobs as data."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

# Paired review snapshots. A source or clause change requires an explicit remap.
# RULEBOOK is this repository's own HOW-WE-BUILD.md; the self-test holds it to the
# page as it stands, so the page cannot change without it. HEMZ holds each pair of
# Hemz-OS's own two files, taken whole and from its protected main: one file of a
# pair beside the other pair's is refused. The first is its main on 29 December
# 2026; the second is what its #626 brings when it merges, reviewed, as it stood at
# 8540c3b. A pair Hemz has left behind is deleted at the next repin.
RULEBOOK = '8becf30beed907c90a6e14f9d4fa3f0e73ed4f6e4f58b1bd627f212ec07ff2ee'
HEMZ = (
    {'AGENTS.md': '85e0ddc8ad82e6c10d20c4b1bf30c72cc391c512ee0d999b32d8116df6bf5528',
     'product-reads/packet.json': 'd6fd7ac1422b7ef4c5e078d2f4aa00cefb8ca779ee386929cdc98b2fa9d8fdba'},
    {'AGENTS.md': '29653e88bd038c4ecb50f518e74710a082b0035a759c6c7811b5c7944e035079',
     'product-reads/packet.json': '2cf3ff5ca8825c2d8b3d9a9d922470bd9f907fe3a8ecbeeadfddbe99cd49438d'},
)


def pinned(digests):
    """Whether these digests, by path, are the rulebook's page and one whole Hemz pair."""
    return digests.get('HOW-WE-BUILD.md') == RULEBOOK and any(
        all(digests.get(path) == digest for path, digest in pair.items()) for pair in HEMZ)


def require(ok):
    if not ok:
        raise ValueError('packet incomplete')


def brief(sources):
    require(pinned({path: sha256(source).hexdigest() for path, source in sources.items()}))
    config = json.loads(sources['product-reads/packet.json'])
    lines = []
    for path in ('HOW-WE-BUILD.md', 'AGENTS.md'):
        groups = config['rules'][path]
        require(set(groups) == set(re.findall(r'^## (.+)$', sources[path].decode(), re.M)))
        for group in groups.values():
            require(group and all(s.strip() for s in group))
            lines.extend(group)
    return config, ('Protected review rules. Block violations.\n' + '\n'.join(lines) + '\n').encode()


def evidence(changed, before, after, config, card, title, protected, proposed=None):
    """Base and head both count. Removing a partner cannot opt a brick out."""
    paths = before | after
    required, ids, unbound = set(), set(), set()
    covered, folders = set(), set()
    def add(test, contract):
        require(test and contract)
        required.update(test)
        required.update(contract)
    active = card.get('approved')
    if active:
        ids.add(active['id'])
        required.update(active['tests'])
    title_id = re.match(r'(B[0-9]+)(?![^\W_])', title.strip())
    if title_id and 'goals/' + title_id[1] + '.md' in paths:
        ids.add(title_id[1])
    lanes = config['lanes']
    for f in changed:
        if f.startswith("app/sockets/") and not any(f in v[1:] for v in lanes.values()):
            raise ValueError("unbound socket")
        lane = re.match(r'app/bricks/([^/]+)/|hosting/test-brick-([a-z0-9-]+)\.mjs$', f)
        if lane:
            name = lane[1] or lane[2]
            number, *socket = lanes[name]
            ids.add(number)
            add(['hosting/test-brick-' + name + '.mjs'], socket)
            continue
        match = re.fullmatch(r'goals/(B[0-9]+)\.md|hosting/test-(b[0-9]+)(?:-[a-z0-9-]+)?\.mjs', f)
        if match:
            ids.add((match[1] or match[2]).upper())
            continue
        if any(f in v[1:] for v in lanes.values()):
            ids.update(v[0] for v in lanes.values() if f in v[1:])
            continue
        # Nearest folder contract, including nested implementation changes.
        for directory in Path(f).parents:
            prefix = '' if str(directory) == '.' else str(directory) + '/'
            local = {p for p in paths if p.startswith(prefix) and '/' not in p[len(prefix):]}
            contracts = {p for p in local if Path(p).name.lower() in ('socket.md', 'contract.md')}
            tests = {p for p in local if re.fullmatch(r'[\w.-]+\.(?:test|spec)\.(?:[cm]?js|tsx?|jsx)|test_[\w-]+\.py', Path(p).name)}
            if tests or contracts:
                add(tests, contracts)
                break
        else:
            if f.endswith(('.js', '.mjs', '.cjs', '.ts', '.jsx', '.tsx', '.html', '.css', '.py')):
                unbound.add(f)
    for number in ids:
        require(re.fullmatch('B[0-9]+', number))
        tests = {p for p in paths if re.fullmatch('hosting/test-' + number.lower() + r'(?:-[a-z0-9-]+)?\.mjs', p)}
        for name, (owner, *socket) in lanes.items():
            if owner == number:
                tests.add('hosting/test-brick-' + name + '.mjs')
                required.update(socket)
        if active and number == active['id']:
            tests.update(active['tests'])
        contract = 'goals/' + number + '.md'
        if contract in before:
            # A title alone cannot justify unrelated files or drop a named suite.
            written = protected(contract).decode()
            covered.update(re.findall(r"`([\w./-]+)`", written))
            tests.update(re.findall(r"`(hosting/test-[\w.-]+\.mjs)`", written))
            if active and number == active['id']:
                # A folder is a standing grant, so only the brick the commission on main
                # approves may name one. In every other card a folder stays prose: inert.
                folders.update(c for c in re.findall(r"`([\w./-]+/)`", written)
                               if '..' not in c and not c.startswith(('/', '.')))
        elif contract in after and proposed:
            # A new card has no protected copy. The suites it names are its evidence, whole
            # from the head. It binds no code: only a card on main covers a path.
            tests.update(re.findall(r"`(hosting/test-[\w.-]+\.mjs)`", proposed(contract).decode()))
        add(tests, [contract])
    # Unmapped product code needs a binding before it can be reviewed: its own path, or
    # the commissioned brick's folder, named with its closing slash by its card on main.
    require(all(f in covered or f in required or f.startswith(tuple(folders)) for f in unbound))
    require(required <= after)
    return sorted(required)


def prepare(tmp, main, head, selected):
    def git(*args):
        return subprocess.check_output(['git', '-C', tmp / 'product', *args], stderr=subprocess.DEVNULL)
    def members(ref):
        return {p.decode(): (mode, oid) for entry in git('ls-tree','-rz',ref).split(b'\0') if entry
                for meta, p in [entry.split(b'\t',1)] for mode, _, oid in [meta.split()]}
    def read(tree, path, limit=300000):
        mode, oid = tree[path]
        require(mode in (b'100644', b'100755'))
        require(0 < int(git('cat-file','-s',oid)) <= limit)
        data = git('cat-file','blob',oid)
        require(data.strip() and b'\0' not in data)
        data.decode()
        return data

    before, after = members(main), members(head)
    config, rules = brief({'HOW-WE-BUILD.md': Path('HOW-WE-BUILD.md').read_bytes(),
                           'AGENTS.md': (tmp / 'brief.txt').read_bytes(),
                           'product-reads/packet.json': read(before, 'product-reads/packet.json')})
    roadmap = json.loads(read(before, 'roadmap.json', 5000000))
    q1, = [i['commission'] for i in roadmap['items'] if i.get('id') == 'Q1']
    policy = config['review_context']
    delta = (tmp / 'since.txt').is_file()
    prior = selected.split('..', 1)[0]
    files = git('diff', '--no-renames', '--name-only', '-z', selected).decode().split('\0')[:-1]
    diff = (tmp / 'diff.txt').read_bytes()
    require(diff == git('diff', selected))
    if len(diff) > 600000:
        raise Oversize(f'diff {len(diff)} > 600000 bytes')
    paths = evidence(files, set(before), set(after), config, q1, (tmp / 'title.txt').read_text(),
                     lambda name: read(before, name), lambda name: read(after, name))
    deferred = set(policy['defer'])
    notices = []
    # A protected server-only check can stand alone only for a literal refusal
    # wording change after a clean, same-assignment read. No price or logic edits.
    if (delta and len(files) == 1 and files[0] in policy['server_message_evidence']
            and git('diff', '--numstat', selected) == ('1\t1\t' + files[0] + '\n').encode()
            and git('diff', '--summary', selected) == b''):
        scope = policy['server_message_evidence'][files[0]]
        if message_only(tmp, prior, diff, scope, paths, q1):
            screen = scope['unchanged_screen_test']
            paths.remove(screen)
            notices.append(screen + ': unchanged screen test omitted on server message reread')
            (tmp / 'message-only').touch()

    sources, whole, records = [], [], []
    def page(path, body, suffix=''):
        return ('\n===== ' + path + suffix + ' =====\n').encode() + body

    for path in files:
        if path in paths or path not in after:
            continue  # whole evidence below, or deletion carried by the diff
        length = int(git('cat-file', '-s', after[path][1]))
        if length > 16000000:
            raise Oversize(f'changed source {length} > 16000000 bytes for context extraction')
        raw = read(after, path, 16000000)
        part = raw
        if len(raw) > 40000 or path in ('PRODUCT.md', 'roadmap.json'):
            proc = subprocess.run([sys.executable, '-IB', 'model-registry/context.py',
                                   'part', path, str(tmp / 'diff.txt')], input=raw,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if proc.returncode == 0 and proc.stdout.strip():
                part = proc.stdout
        suffix = f', the parts the change touches only (of {len(raw)} bytes)' if part != raw else ''
        (records if path in deferred else sources).append(page(path, part, suffix))

    for path in paths:
        require(re.fullmatch(r'[\w./-]+\.(?:md|[cm]?js|tsx?|jsx|py)', path))
        require(not any(part.startswith('.') for part in path.split('/')))
        require(not re.search('secret|credential|password|private[-_]?key|token', path, re.I))
        size = int(git('cat-file', '-s', after[path][1]))
        if size > LIMIT:
            raise Oversize(f'whole evidence file {size} > {LIMIT} bytes')
        whole.append(page(path, read(after, path)))

    source, evidence_bytes = b''.join(sources), b''.join(whole)
    # Paths are private. Only byte counts may reach the public workflow log.
    mandatory = source + evidence_bytes
    if len(mandatory) > LIMIT:
        raise Oversize(f'changed context {len(source)} + whole tests/contracts {len(evidence_bytes)}'
                       f' = {len(mandatory)} > {LIMIT} bytes even without MAP.md and QUEUE.md')
    for notice in notices:
        mandatory += page(notice, b'')
    (tmp / 'mandatory').write_bytes(mandatory)
    (tmp / 'deferred-context').write_bytes(b''.join(records))
    (tmp / 'required.txt').write_bytes(b''.join(p.encode()+b'\0' for p in paths))
    (tmp / 'reserved.txt').write_bytes(b''.join(p.encode()+b'\0' for p in sorted(set(paths) | set(files))))
    require(isinstance(q1['paused'], bool))
    state = 'paused' if q1['paused'] else 'unpaused'
    (tmp / 'packet.txt').write_bytes(rules + f'Protected Q1: {state}. No authority conveyed.\n'.encode())
    (tmp / 'pages.txt').write_bytes(mandatory)


LIMIT = 300000


class Oversize(Exception):
    pass


def message_only(tmp, prior, diff, scope, paths, card):
    if set(paths) != set(scope.values()):
        return False
    active = card.get('approved')
    if active and (scope['contract'] != 'goals/' + active['id'] + '.md'
                   or not active['tests'] or set(active['tests']) != {scope['test']}):
        return False
    if not re.fullmatch('[0-9a-f]{40}', prior) or not (tmp / 'prior-check.json').exists():
        return False
    runs = json.loads((tmp / 'prior-check.json').read_bytes())['check_runs']
    if len(runs) >= 100 or any(str(r.get('app', {}).get('id')) != os.environ.get('REVIEWER_APP_ID')
                              or r.get('name') != 'juku-reviewer' or r.get('head_sha') != prior
                              or r.get('status') != 'completed' for r in runs):
        return False
    binding = subprocess.check_output(['git','hash-object','model-registry/registry.json']).decode().strip()
    if not runs or any(r.get('conclusion') != 'success' or r.get('external_id') != binding for r in runs):
        return False
    if not (tmp / 'since.txt').read_text().startswith('earlier read: ' + prior + '\n\nverdict: success\n'):
        return False
    edits = [line for line in diff.splitlines() if line.startswith((b'-', b'+'))
             and not line.startswith((b'--- ', b'+++ '))]
    if len(edits) != 2 or [e[:1] for e in edits] != [b'-', b'+']:
        return False
    pattern = rb"([ \t]*sendJson\(res, 400, \{ error: ')[A-Za-z ,.!?-]+(' \}\);)"
    return all(re.fullmatch(pattern, e[1:]) for e in edits)


def finish(tmp):
    dest = tmp / 'pages.txt'
    pages = dest.read_bytes()
    require(pages.startswith((tmp / 'mandatory').read_bytes()))
    extra = (tmp / 'deferred-context').read_bytes()
    if (tmp / 'deferred-records').exists():
        extra += (tmp / 'deferred-records').read_bytes()
    if extra and (len(pages) + len(extra) > LIMIT or (tmp / 'message-only').exists()):
        extra = b'\n===== MAP.md and QUEUE.md records omitted for packet budget or scoped reread =====\n'
    if len(pages) + len(extra) > LIMIT:
        raise Oversize(f'context, evidence and notices {len(pages)+len(extra)} > {LIMIT} bytes after deferring records')
    dest.write_bytes(pages + extra)


def selftest():
    """evidence() on made-up paths: what a card binds on main, and before it is there."""
    card, suite, other, code = 'goals/B7.md', 'hosting/test-old.mjs', 'hosting/test-new.mjs', 'app/x.js'
    inside, beside = 'app/eng/x.js', 'app/engine.js'
    names = lambda *found: lambda path: ' '.join('`%s`' % f for f in found).encode()
    b7, b8, card8 = {'approved': {'id': 'B7', 'tests': [suite]}}, {'approved': {'id': 'B8', 'tests': [suite]}}, 'goals/B8.md'
    only7 = lambda path: names(suite, 'app/eng/')(path) if path == card else b''
    def pick(changed, before, after, protected, proposed, commission=None):
        try:
            return evidence(changed, set(before), set(after), {'lanes': {}}, commission or {}, 'B7 card', protected, proposed)
        except ValueError:
            return 'refused'
    cases = [
        ('a new card is read with the suites it names', [card], [suite], [card, suite],
         None, names(suite), [card, suite]),
        ('a new card that names no suite is refused', [card], [suite], [card, suite],
         None, names(), 'refused'),
        ('a new card that names a suite the head does not hold is refused', [card], [suite], [card, suite],
         None, names(other), 'refused'),
        ('a new card binds no code, whatever it names', [card, code], [suite], [card, suite, code],
         None, names(suite, code), 'refused'),
        ('a card on main binds the code it names', [code], [card, suite], [card, suite, code],
         names(suite, code), names(), [card, suite]),
        ('a card on main keeps its named suite when the head names another', [card], [card, suite, other],
         [card, suite, other], names(suite), names(other), [card, suite]),
        ('a card on main cannot drop its named suite', [card, suite], [card, suite], [card],
         names(suite), names(), 'refused'),
        ("the commissioned brick's card on main binds new code in a folder it names", [inside], [card, suite],
         [card, suite, inside], names(suite, 'app/eng/'), names(), [card, suite], b7),
        ('and nothing beside that folder', [beside], [card, suite], [card, suite, beside],
         names(suite, 'app/eng/'), names(), 'refused', b7),
        ('a name without its closing slash is a file, never a folder', [inside], [card, suite],
         [card, suite, inside], names(suite, 'app/eng'), names(), 'refused', b7),
        ('a new card binds no folder either, commissioned or not', [card, inside], [suite], [card, suite, inside],
         None, names(suite, 'app/eng/'), 'refused', b7),
        ('with no commission a folder in a card on main is prose and binds nothing', [inside], [card, suite],
         [card, suite, inside], names(suite, 'app/eng/'), names(), 'refused'),
        ("nor does it bind under another brick's commission", [inside], [card, card8, suite],
         [card, card8, suite, inside], only7, names(), 'refused', b8),
    ]
    bad = 0
    for label, changed, before, after, protected, proposed, want, *commission in cases:
        got = pick(changed, before, after, protected, proposed, *commission)
        if got != want:
            bad += 1
            print('FAIL: %s: got %s, expected %s' % (label, got, want))
    # The pins. The page as it stands is the first: a change to it that leaves its
    # pin behind would refuse every paid Hemz read (as #470 did, unseen).
    page = Path(__file__).resolve().parent.parent / 'HOW-WE-BUILD.md'
    rulebook = {'HOW-WE-BUILD.md': sha256(page.read_bytes()).hexdigest()}
    if rulebook['HOW-WE-BUILD.md'] != RULEBOOK:
        bad += 1
        print("FAIL: HOW-WE-BUILD.md changed and its pin did not. Check that the rules in Hemz-OS's "
              "product-reads/packet.json still say what the page says, then set RULEBOOK in "
              "product-reads/packet.py to %s" % rulebook['HOW-WE-BUILD.md'])
    pins = [('a whole Hemz pair beside the pinned page', dict(HEMZ[0], **{'HOW-WE-BUILD.md': RULEBOOK}), True),
            ('the other whole pair', dict(HEMZ[-1], **{'HOW-WE-BUILD.md': RULEBOOK}), True),
            ('one file of each pair', {'HOW-WE-BUILD.md': RULEBOOK, 'AGENTS.md': HEMZ[0]['AGENTS.md'],
                                       'product-reads/packet.json': HEMZ[-1]['product-reads/packet.json']}, len(HEMZ) == 1),
            ('a page that is not the pinned one', dict(HEMZ[0], **{'HOW-WE-BUILD.md': '0' * 64}), False),
            ('a Hemz file missing', {'HOW-WE-BUILD.md': RULEBOOK, 'AGENTS.md': HEMZ[0]['AGENTS.md']}, False)]
    for label, digests, want in pins:
        if pinned(digests) is not want:
            bad += 1
            print('FAIL: %s: must be %s' % (label, 'taken' if want else 'refused'))
    print('packet.py selftest: %d cases, %d failed' % (len(cases) + len(pins) + 1, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(selftest())
    try:
        tmp = Path(sys.argv[1])
        if sys.argv[2:] == ['--finish']:
            finish(tmp)
        else:
            prepare(tmp, *sys.argv[2:])
    except Oversize as exc:
        # Supersede the preliminary diff-only flag. Also fail the gather step:
        # the existing cleanup records a non-verdict and no provider step runs.
        if os.environ.get('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
                print('too_big=yes', file=output)
                print(f'packet_refusal=oversize {exc}', file=output)
        sys.exit(f'Protected packet refused: oversize {exc}. Nothing sent.')
    except Exception:
        sys.exit('Protected packet or brick evidence missing, changed, unsafe or over budget. Stop.')
