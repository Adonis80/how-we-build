#!/usr/bin/env bash
# A few short checks. They run after a push to main and block nothing: a red run
# is a fault to fix, never a hold on a merge.
set -uo pipefail
cd "$(dirname "$0")"
fail=0
bad() { echo "FAIL: $1"; fail=1; }

python3 -I size-hook/test.py || bad "size-hook: see above"
python3 -I model-registry/resolve.py model-registry/registry.json --check || bad "model-registry/registry.json does not resolve"
python3 -I model-registry/build.py --selftest || bad "model-registry/build.py: see above"
python3 -I board/build.py --selftest || bad "board/build.py no longer renders the Roadmap"
python3 -I product-reads/style-lock.py --selftest || bad "product-reads/style-lock.py: see above"
python3 -I product-reads/style-lock.py kit . || bad "the Juku style kit: see above"

# Every library page a rule page names exists.
for f in $(grep -ohP '(?<![A-Za-z0-9._-])library/[A-Za-z0-9._-]+\.(md|css|png)' ./*.md library/*.md | grep -v upgrade-log | sort -u); do
  [ -f "$f" ] || echo "note: $f is named but does not exist"
done

# Nothing that looks like a secret. The value is never printed: these logs are public.
pattern='(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,})'
hits=$(grep -RnE --exclude-dir=.git "$pattern" . | cut -d: -f1,2)
[ -z "$hits" ] || bad "looks like a secret at: $hits"

[ "$fail" -eq 0 ] && echo "check.sh: all clear"
exit "$fail"
