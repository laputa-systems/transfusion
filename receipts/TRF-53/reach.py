#!/usr/bin/env python3
"""Reachability over owned Blood code. Read-only.

  python3 -I reach.py <repo> dead        unreachable top-level items (fn/const/struct/enum)
  python3 -I reach.py <repo> dup [N]     fn pairs whose token streams match after renaming (>= N lines)
  python3 -I reach.py <repo> arms         as `dead`, after masking `if x == K {..}` arms whose constant K is never
                                          produced anywhere (only compared); iterated to a fixed point
  python3 -I reach.py <repo> who NAME..  every reference to NAME (code only)

Tokens are taken after dropping strings, chars and comments. Name resolution is by spelling:
a free item is used by NAME not preceded by '.', or by bxsh./formats./compress./unicode./xz. NAME;
a method X.y is used by any `.y` whose dotted chain does not start with `std`;
and an owner's sibling methods, called bare inside X.*, also count. Names shared with
locals or fields therefore keep an item alive: the dead list is a lower bound, never a guess.
Roots: fn main, and (reported separately) everything the tests and inline `test` blocks mention.
"""
import re, sys, pathlib, collections
root, mode = pathlib.Path(sys.argv[1]), sys.argv[2]
TOK = re.compile(r'''"(?:\\.|[^"\\])*"|'(?:\\.[^']*|[^'\\])'|//[^\n]*|[A-Za-z_]\w*|\d[\w]*|\n|[^\s]''')
PK = {'bxsh','formats','compress','unicode','xz'}
HEAD = re.compile(r'^(?:pub )?(?:priv )?(?:(?:extern|inline|shareable|linear|copies) )*(fn|const|struct|enum|test|union|type)\b *([A-Za-z_][\w.]*)?')
class N: pass
nodes = []
def toks(text):
    line = 1; out = []
    for m in TOK.finditer(text):
        t = m[0]
        if t == '\n': line += 1; continue
        if t.startswith('//'): continue
        if t[0] == '"': out.append((line, t)); line += t.count('\n'); continue
        out.append((line, t))
    return out
def refs(ts):
    r = []
    for i, (ln, t) in enumerate(ts):
        if not (t[0].isalpha() or t[0] == '_'): continue
        if i and ts[i-1][1] == '.' :
            j = i-2
            first = ts[j][1] if j >= 0 else ''
            while j-1 >= 0 and ts[j-1][1] == '.' and re.match(r'\w', ts[j][1]): j -= 2; first = ts[j][1]
            if first == 'std': continue
            r.append(('free' if first in PK and i >= 2 and ts[i-2][1] in PK else 'dot', t, ln))
        else: r.append(('free', t, ln))
    return r
files = [p for d in ('apps','libs') for p in sorted((root/d).rglob('*.blood')) if p.name != 'package.blood']
for p in files:
    text = p.read_text(); L = text.split('\n'); T = toks(text)
    istest = '/tests/' in str(p); rel = str(p.relative_to(root))
    heads = []
    for i, l in enumerate(L):
        if l and not l[0].isspace():
            m = HEAD.match(l)
            if m: heads.append((i+1, m[1], m[2] or ''))
    bylines = collections.defaultdict(list)
    for t in T: bylines[t[0]].append(t)
    for k, (s, kind, name) in enumerate(heads):
        lim = heads[k+1][0]-1 if k+1 < len(heads) else len(L)
        e = s
        depth = 0
        for j in range(s, lim+1):
            for _, t in bylines[j]:
                if t in '([{' : depth += 1
                elif t in ')]}' : depth -= 1
            e = j
            if depth <= 0: break
        n = N(); n.file, n.s, n.e, n.kind, n.name = rel, s, e, kind, name
        # leading doc comment and attributes belong to the item
        a = s-1
        while a >= 1 and re.match(r'(//|@)', L[a-1]): a -= 1
        n.loc = e-a
        n.toks = [t for j in range(s, e+1) for t in bylines[j]]
        n.test = istest or kind == 'test'; n.refs = refs(n.toks); nodes.append(n)
idx, own = collections.defaultdict(list), collections.defaultdict(list)
for n in nodes:
    if n.test: continue
    if '.' in n.name:
        idx['dot', n.name.split('.')[-1]].append(n); own[tuple(n.name.rsplit('.', 1))].append(n)
    else: idx['free', n.name].append(n)
def reach(rs):
    seen = set(); st = list(rs)
    while st:
        n = st.pop()
        if id(n) in seen: continue
        seen.add(id(n))
        ow = n.name.rsplit('.', 1)[0] if '.' in n.name else None
        for k, t, _ in n.refs:
            st += idx.get((k, t), [])
            if ow and k == 'free': st += own.get((ow, t), [])
    return seen
masked = collections.defaultdict(set)   # id(node) -> masked token positions
arms = {}
def span(ts, i, o='{', c='}'):
    d = 0
    for j in range(i, len(ts)):
        if ts[j][1] == o: d += 1
        elif ts[j][1] == c:
            d -= 1
            if d == 0: return j
    return len(ts)-1
def never_produced():
    made, names = set(), {n.name for n in nodes if n.kind == 'const' and not n.test}
    for n in nodes:
        if n.test or not (n.kind != 'fn' or id(n) in live): continue
        ts, mk = n.toks, masked[id(n)]
        for i, (_, t) in enumerate(ts):
            if t not in names or i in mk or (n.kind == 'const' and n.name == t): continue
            b = ''.join(x[1] for x in ts[max(0, i-2):i]); a = ''.join(x[1] for x in ts[i+1:i+3])
            if b.endswith(('==', '!=')) or a in ('==', '!=', '=>'): continue
            made.add(t)
    return names - made
def mask(dead):
    new = 0
    for n in nodes:
        if n.test or n.kind != 'fn': continue
        ts, mk = n.toks, masked[id(n)]
        for i, (_, t) in enumerate(ts):
            if t != 'if' or i in mk: continue
            d, j = 0, i+1
            while j < len(ts) and not (ts[j][1] == '{' and d == 0):
                d += (ts[j][1] in '([') - (ts[j][1] in ')]'); j += 1
            cond = [x[1] for x in ts[i+1:j]]
            terms, cur, d = [], [], 0
            for k, x in enumerate(cond):
                d += (x in '([') - (x in ')]')
                if d == 0 and x == '|' and (cond[k-1] == '|' or k+1 < len(cond) and cond[k+1] == '|'):
                    if cur: terms.append(cur)
                    cur = []
                else: cur.append(x)
            terms.append(cur)
            def isdead(t):
                flat = 0
                for q in range(len(t)):
                    flat += (t[q] in '([') - (t[q] in ')]')
                    if flat == 0 and t[q] in dead and t[q-2:q] == ['=', '=']: return True
                return False
            if terms and all(isdead(t) for t in terms):
                e = span(ts, j); mk.update(range(i, e+1)); new += 1
                arms[id(n), i] = (n, ts[i][0], ts[e][0], ' '.join(cond)[:120])
    for n in nodes: n.refs = refs2(n)
    return new
def refs2(n):
    mk = masked[id(n)]
    if not mk: return n.refs
    return refs([t if i not in mk else (t[0], '""') for i, t in enumerate(n.toks)])
mains = [n for n in nodes if n.kind == 'fn' and n.name == 'main' and not n.test]
if mode == 'arms':
    while True:
        live = reach(mains)
        if not mask(never_produced()): break
    for n, a, b, c in sorted(arms.values(), key=lambda x: (x[0].file, x[1])):
        if id(n) in live: print('arm', 'if', b-a+1, f'{n.file}:{a}', f'{n.name}: {c}', sep='\t')
    tests = [n for n in nodes if n.test]
    mode = 'dead'
prod = reach([n for n in nodes if n.kind == 'fn' and n.name == 'main' and not n.test])
if mode == 'dead':
    alln = reach([n for n in nodes if n.test or (n.kind == 'fn' and n.name == 'main')])
    tot = collections.Counter()
    print('status\tkind\tlines\tfile:line\tname')
    for n in sorted(nodes, key=lambda n: (n.file, n.s)):
        if n.test or id(n) in prod: continue
        st = 'test-only' if id(n) in alln else 'dead'
        tot[st] += n.loc; tot[st+' items'] += 1
        print(st, n.kind, n.loc, f'{n.file}:{n.s}', n.name, sep='\t')
    print(dict(tot), 'items', len(nodes), file=sys.stderr)
elif mode == 'who':
    for w in sys.argv[3:]:
        for n in nodes:
            hit = [l for k, t, l in n.refs if t == w.split('.')[-1] and n.name != w]
            if hit: print(w, n.file, n.name or n.kind, hit, sep='\t')
elif mode == 'dup':
    mn = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    KW = set('fn let mut return if else for in match fail while break continue true false none try'.split())
    ex, al = collections.defaultdict(list), collections.defaultdict(list)
    for n in nodes:
        if n.test or n.kind != 'fn' or n.e-n.s+1 < mn: continue
        ts = [t for _, t in n.toks]
        body = ts[ts.index('('):]
        ex[tuple(body)].append(n)
        ren = {}
        al[tuple(t if i and body[i-1] == '.' or not re.match(r'[a-z_]\w*$', t) or t in KW or (i+1 < len(body) and body[i+1] == '(') else ren.setdefault(t, f'v{len(ren)}') for i, t in enumerate(body))].append(n)
    for lab, d in (('exact', ex), ('renamed', al)):
        for g in sorted(d.values(), key=lambda g: -sum(x.loc for x in g)):
            if len(g) > 1: print(lab, sum(x.loc for x in g)-max(x.loc for x in g), ' | '.join(f'{x.name}@{x.file.split("/")[-1]}:{x.s}({x.loc})' for x in g), sep='\t')
