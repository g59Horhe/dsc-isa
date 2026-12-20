#!/usr/bin/env python3
"""Print the issue sequence of a counterexample: trace.py DIR/engine_0/trace.vcd
Shows the program (slot instructions, counts, addresses), then one line per cycle with an
issue (or an interrupt/debug request), marking the first issue at an unexpected address."""
import re, sys
f = open(sys.argv[1]).read()
ids, scope = {}, []
for tok in re.finditer(r'\$scope\s+\w+\s+(\S+)\s+\$end|\$upscope|\$var\s+\w+\s+\d+\s+(\S+)\s+(\S+)', f[:f.index('$enddefinitions')]):
    if tok.group(1): scope.append(tok.group(1))
    elif tok.group(0).startswith('$upscope'): scope.pop()
    elif len(scope) == 1: ids.setdefault(tok.group(2), []).append(tok.group(3))
val, rows, t = {}, [], None
for line in f[f.index('$enddefinitions'):].split('\n')[1:]:
    line = line.strip()
    if not line: continue
    if line[0] == '#':
        if t is not None and t % 10 == 0: rows.append((t // 10, dict(val)))
        t = int(line[1:]); continue
    if line[0] == 'b': v, i = line[1:].split()
    elif line[0] in '01xz': v, i = line[0], line[1:]
    else: continue
    for n in ids.get(i, []): val[n] = v
num = lambda v: int(v, 2) if v and set(v) <= set('01') else None
first = rows[0][1]
N = len(first.get('sz', ''))
sz, kind = num(first.get('sz')), num(first.get('kind'))
KW = len(first.get('kind', '')) // N
K32 = ['addi', 'mulh', 'cv.lw', 'lw']; K16 = ['c.addi', 'c.mv', 'c.lw', 'c.add']
lay = ' '.join((K32 if sz >> i & 1 else K16)[kind >> (KW * i) & ((1 << KW) - 1)] for i in range(N))
cnts = ' '.join(f"{k}={num(first.get(k))}" for k in ('cnt', 'c0', 'c1', 'B', 'A', 'Bn', 'Ct', 'END', 'E0') if k in first)
print(f"program: slots [{lay}] {cnts}")
for c, v in rows:
    tag = ' '.join(k for k in ('irq', 'dbg') if v.get(k) == '1')
    if v.get('issue') == '1':
        pc, ex = num(v.get('pc_id')), num(v.get('exp_pc'))
        mark = '' if v.get('bad') != '1' else '   <-- expected %#x' % ex
        print(f"cycle {c:3d}: issue {pc:#06x}{mark} {tag}")
    elif tag:
        print(f"cycle {c:3d}: {tag}")
