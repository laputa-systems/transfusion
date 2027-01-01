#!/usr/bin/env python3
"""Repeated blocks of identical code lines (whitespace/comments ignored). Read-only.
Usage: python3 -I blocks.py <repo> [min_lines=10]   Greedy, longest first, each line counted once as a copy."""
import sys, re, pathlib, collections
S = sorted(pathlib.Path(sys.argv[1], 'apps/bxsh/src').glob('*.blood')); MIN = int(sys.argv[2]) if len(sys.argv) > 2 else 10
seq = []; fnat = []
for f in S:
    if 'data' in f.name: continue
    cur = ''
    for i, l in enumerate(f.read_text().split('\n')):
        m = re.match(r'(?:pub |priv )*fn ([\w.]+)', l)
        if m: cur = m[1]
        t = re.sub(r'\s+', ' ', re.sub(r'(?<!:)//.*', '', l)).strip()
        if t: seq.append((t, f.name, i+1, cur))
    seq.append((object(), f.name, 0, ''))
idx = collections.defaultdict(list)
for i in range(len(seq)-MIN): idx[tuple(x[0] for x in seq[i:i+MIN])].append(i)
runs = []
for i in range(len(seq)-MIN):
    for j in idx[tuple(x[0] for x in seq[i:i+MIN])]:
        if j <= i or seq[i-1][0] == seq[j-1][0]: continue
        n = 0
        while i+n < j and j+n < len(seq) and seq[i+n][0] == seq[j+n][0]: n += 1
        if n >= MIN: runs.append((n, i, j))
used = set(); pairs = collections.Counter(); tot = 0
for n, i, j in sorted(runs, key=lambda r: -r[0]):
    new = [k for k in range(j, j+n) if k not in used]
    if len(new) < MIN: continue
    used.update(new); tot += len(new); a, b = seq[i], seq[j]
    pairs[a[3], b[3]] += len(new)
    print(len(new), f'{a[1]}:{a[2]} {a[3]}', f'{b[1]}:{b[2]} {b[3]}', sep='\t')
print('total copied lines', tot, file=sys.stderr)
for (a, b), c in pairs.most_common(40): print('PAIR', c, a, b, sep='\t', file=sys.stderr)
