#!/usr/bin/env python3
"""Count repeated line-level idioms in owned Blood sources. Read-only. Usage: python3 -I idioms.py <repo>"""
import re, sys, pathlib
S = sorted(pathlib.Path(sys.argv[1], 'apps/bxsh/src').glob('*.blood'))
W = r'[ \t]*'
P = {
 # a loop whose whole body is destroy(v[i]); counter declaration included
 'destroy_all_loop': rf'(?:{W}let (\w+)(?:: u64)? = 0u64\n|{W}(\w+) = 0u64\n)?{W}while (\w+) < (\w+)\.len\(\) \{{(?:\n{W}|{W})let _ = (?:\w+\.)*destroy\(\4\[\3\]\)(?:;|\n){W}\3 = \3 \+ 1u64(?:\n{W}|{W})\}}\n',
 'result_ok_consume': rf'{W}let (\w+) = ((?:\w+\.)*)new_result_ok\((\w+)\)\n{W}(?:if \3 != 0u32 \{{ )?let _ = (?:\w+\.)*destroy\(\3\)(?: \}})?\n',
 'vec_scan_contains': rf'{W}while (\w+) < (\w+)\.len\(\) \{{\n{W}if \2\[\1\] == \w+ \{{ return true \}}\n{W}\1 = \1 \+ 1u64\n{W}\}}\n{W}false\n',
 'push_i64_temp': rf'{W}let (\w+) = ""\n{W}\1\.push_i64\([^\n]*\)\n',
 'list_collect_loop': rf'{W}while (\w+) < \w+ \{{\n{W}\w+\.push\((?:\w+\.)*list_at\(\w+, \1\)\)\n{W}\1 = \1 \+ 1u32\n{W}\}}\n',
}
print('idiom\tcount\tlines\tper file')
for k, p in P.items():
    r = re.compile(p); tot = lines = 0; per = []
    for f in S:
        t = f.read_text(); ms = list(r.finditer(t))
        if ms: per.append(f'{f.name}:{len(ms)}')
        tot += len(ms); lines += sum(m[0].count('\n') for m in ms)
    print(k, tot, lines, ' '.join(per), sep='\t')
