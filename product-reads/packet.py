"""Hemz first packet. Protected text only for instructions. Read head blobs as data."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

# Paired review snapshot. A source or clause change requires an explicit remap.
PINS = {
    'HOW-WE-BUILD.md': 'e4ec1872cee1328214f832187ac424b5e422031d23cb3c59c297952dd1bdd8ad',
    'AGENTS.md': '85e0ddc8ad82e6c10d20c4b1bf30c72cc391c512ee0d999b32d8116df6bf5528',
    'product-reads/packet.json': 'cf33e0132065fd49dfb024621e99177df44db491bc989e9c556323d3babadb6e',
}


def require(ok):
    if not ok:
        raise ValueError('packet incomplete')


def brief(sources):
    for path, digest in PINS.items():
        require(sha256(sources[path]).hexdigest() == digest)
    config = json.loads(sources['product-reads/packet.json'])
    lines = []
    for path in ('HOW-WE-BUILD.md', 'AGENTS.md'):
        groups = config['rules'][path]
        require(set(groups) == set(re.findall(r'^## (.+)$', sources[path].decode(), re.M)))
        for group in groups.values():
            require(group and all(s.strip() for s in group))
            lines.extend(group)
    return config, ('Protected review rules. Block violations.\n' + '\n'.join(lines) + '\n').encode()


def evidence(changed, before, after, config, card, title, protected):
    """Base and head both count. Removing a partner cannot opt a brick out."""
    paths = before | after
    required, ids, unbound = set(), set(), set()
    covered = set()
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
        add(tests, [contract])
    # Unmapped product code needs a binding before it can be reviewed.
    require(unbound <= (covered | required))
    require(required <= after)
    return sorted(required)


def prepare(tmp, main, head):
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
    changed = (tmp / 'changed.txt').read_bytes().decode().split('\0')[:-1]
    paths = evidence(changed, set(before), set(after), config, q1, (tmp / 'title.txt').read_text(),
                     lambda name: read(before, name))
    pages = bytearray()
    for path in paths:
        require(re.fullmatch(r'[\w./-]+\.(?:md|[cm]?js|tsx?|jsx|py)', path))
        require(not any(part.startswith('.') for part in path.split('/')))
        require(not re.search('secret|credential|password|private[-_]?key|token', path, re.I))
        pages.extend(('\n===== %s =====\n' % path).encode())
        pages.extend(read(after, path, 300000 - len(pages)))
    (tmp / 'required.txt').write_bytes(b''.join(p.encode()+b'\0' for p in paths))
    require(isinstance(q1['paused'], bool))
    state = 'paused' if q1['paused'] else 'unpaused'
    (tmp / 'packet.txt').write_bytes(rules + f'Protected Q1: {state}. No authority conveyed.\n'.encode())
    (tmp / 'pages.txt').write_bytes(pages)


if __name__ == '__main__':
    try:
        prepare(Path(sys.argv[1]), *sys.argv[2:])
    except Exception:
        sys.exit('Protected packet or brick evidence missing, changed, unsafe or over budget. Stop.')
