#!/usr/bin/env python3
"""Review round R12: the decomposition with a real requantisation multiplier (sw/requant.h REQUANT_MUL).

Datasets: results/wait0_rqmul{1,2}_{dw3,dw5,pw}_pad{0,1}.csv (collected like every wait-0 set: one binary per row,
counters from the core's event signals). Mode 1 multiply-add-shift, (acc*23 + 1024) >> 11; mode 2 the CMSIS-NN
single-rounding high multiply, Q31 0.7071 and shift 6, through mulh (five cycles on CV32E40P). Both saturate with the
default branch-free sequence, or cv.clip in the clip cells. Clip cells come in two forms: '_clip' keeps the scalar
add-and-shift before cv.clip, '_clipf' fuses it into Xpulp's cv.addRN (one instruction, same arithmetic).

  --align   rebuild every binary as harness/collect_wait0.sh does, assert it reproduces the collected cycle count,
            run it with --redir-pc and count Ba (rule A of align_term.py) and J; writes wait0_rqmul_align.csv.
  (default) checksums against requant_mul_ref.py; Eq. 1 residuals with the mulh term (four cycles beyond the
            instruction per mulh, from the CV32E40P manual's instruction table); the full extension's speedup over
            the stronger of the hand kernel and -O3; Shapley values over the 2^3 grid with each clip form.
Run from results/."""
import csv, collections, itertools, math, os, re, subprocess, sys, tempfile
from requant_mul_ref import reference
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RISCV_BIN = os.environ.get('RISCV_BIN', '/opt/riscv/bin')
GCC = f'{RISCV_BIN}/riscv32-unknown-elf-gcc'; OBJCOPY = f'{RISCV_BIN}/riscv32-unknown-elf-objcopy'; OBJDUMP = f'{RISCV_BIN}/riscv32-unknown-elf-objdump'
SIM = f'{ROOT}/harness/obj_pulp/Vcv32e40p_core'
XP = '-DXPULP_CTRL=1'; CL = '-DREQUANT_CLIP=1'; FU = '-DREQUANT_CLIP=1 -DRQ_FUSE=1'
SRC = {'simd_pair0_asm': 'sw/dwconv_simd_pair_asm.c', 'simd_pair1_asm': 'sw/dwconv_simd_pair_asm.c', 'scalar_asm': 'sw/dwconv_asm.c', 'simd_unal_asm': 'sw/dwconv_simd_asm.c', 'simd_al_asm': 'sw/dwconv_simd_al_asm.c', 'scalar_O3': 'sw/dwconv_opt.c',
       'dw5_os_asm': 'sw/dwconv5_os_asm.c', 'dw5_simd': 'sw/dwconv5_simd_asm.c', 'dw5_C_O3': 'sw/dwconv5.c',
       'pw_asm': 'sw/pwconv_asm.c', 'pw_simd_asm': 'sw/pwconv_simd_asm.c', 'pw_C_O3': 'sw/pwconv.c'}
FAM = {  # family: (scalar grid kernel, SIMD grid kernels, -O3 C kernel, outputs per shape)
  'dw3': ('scalar_asm', ('simd_pair0_asm', 'simd_pair1_asm', 'simd_unal_asm', 'simd_al_asm'), 'scalar_O3', lambda c, h, w: c * (h - 2) * (w - 2)),
  'dw5': ('dw5_os_asm', ('dw5_simd',), 'dw5_C_O3', lambda c, h, w: c * (h - 4) * (w - 4)),
  'pw': ('pw_asm', ('pw_simd_asm',), 'pw_C_O3', lambda ci, co, h, w: co * h * w)}
NAMES = {'dw3': '3x3 dw', 'dw5': '5x5 dw', 'pw': '1x1 pw'}

def cflags(kernel, mode):
    """cflags of a collected kernel name, as harness/collect_wait0.sh built it (results/../scratch collect script)"""
    if kernel.endswith('_O3'): return f'-O3 -DREQUANT_MUL={mode}'
    m = re.fullmatch(r'(.+)_(rv|xp)(_clipf|_clip)?', kernel); base, ctl, cl = m.groups()
    pm = re.fullmatch(r'simd_pair(\d)_asm', base)   # review round R13: the paired-output kernels
    return ' '.join(x for x in ('-O2', f'-DPAIR_MERGE={pm[1]}' if pm else '', XP if ctl == 'xp' else '', {'_clip': CL, '_clipf': FU}.get(cl, ''), f'-DREQUANT_MUL={mode}') if x)
def source(kernel): return SRC[kernel if kernel.endswith('_O3') else re.fullmatch(r'(.+)_(rv|xp)(_clipf|_clip)?', kernel)[1]]

def load(fn):
    d = collections.OrderedDict()
    for r in csv.DictReader(l for l in open(fn) if not l.startswith('DONE')):
        assert r['value'].isdigit(), (fn, r)   # BUILDFAIL / RUNFAIL / HWLOOPFAIL rows stop the analysis
        d.setdefault((r['shape'], r['kernel']), {})[r['event']] = int(r['value']); d[(r['shape'], r['kernel'])]['chk'] = int(r['chk'])
    for v in d.values():
        v['instr'] = v['ev1']; v['ldstall'] = v['ev2']; v['loads'] = v['ev5']; v['brtaken'] = v['ev9']; v['split'] = v['dread'] - v['loads']
    return d
DATA = {(m, f, p): load(f'wait0_rqmul{m}_{f}_pad{p}.csv') for m in (1, 2) for f in FAM for p in (0, 1)}
for m in (1, 2):   # review round R13: the paired-output 3x3 kernels join the 3x3 family
    for p in (0, 1): DATA[(m, 'dw3', p)].update(load(f'wait0_rqmul{m}_pair_dw3_pad{p}.csv'))

def shape_defs(s):
    f = s.split('x')
    return ['-DCI=%s' % f[0], '-DCO=%s' % f[1], '-DH=%s' % f[2], '-DW=%s' % f[3]] if len(f) == 4 else ['-DCH=%s' % f[0], '-DH=%s' % f[1], '-DW=%s' % f[2]]
def instr_len(elf):
    ln = {}
    for l in subprocess.run([OBJDUMP, '-d', elf], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s', l)
        if m: ln[int(m[1], 16)] = len(m[2]) // 2
    return ln

if '--align' in sys.argv:
    tmp = tempfile.mkdtemp(prefix='rqmul_'); out = []
    for (m, f, p), d in sorted(DATA.items()):
        for (s, k), v in d.items():
            elf = f'{tmp}/x.elf'
            subprocess.run([GCC, '-I', 'sw', '-march=rv32imc', '-mabi=ilp32', '-nostdlib', '-nostartfiles', *cflags(k, m).split(), f'-DCODE_PAD={p}', *shape_defs(s), '-T', 'sw/link.ld', 'sw/crt0.S', source(k), '-o', elf], cwd=ROOT, check=True, capture_output=True)
            subprocess.run([OBJCOPY, '-O', 'binary', elf, f'{tmp}/x.bin'], check=True)
            with open(f'{tmp}/x.hex', 'w') as h: subprocess.run(['python3', 'sw/bin2hex.py', f'{tmp}/x.bin'], cwd=ROOT, check=True, stdout=h)
            r = subprocess.run([SIM, '--hex', f'{tmp}/x.hex', '--cycles', '50000000', '--wait', '0', '--redir-pc', f'{tmp}/redirpc.txt'], capture_output=True, text=True, check=True).stdout
            cyc = int(re.search(r'MEASURED (\d+)', r)[1]); jumps = int(re.search(r'\bev7=(\d+)', r)[1])
            assert cyc == v['cycles'], (m, f, p, s, k, cyc, v['cycles'])
            ln = instr_len(elf); ba = 0; nred = 0
            for l in open(f'{tmp}/redirpc.txt'):
                t, n = l.split(); t = int(t, 16); n = int(n); nred += n
                assert t in ln, (k, hex(t))
                if t % 4 == 2 and ln[t] == 4: ba += n
            out.append((m, f, s, k, p, cyc, nred, ba, jumps))
    with open('wait0_rqmul_align.csv', 'w') as fo:
        fo.write('mode,family,shape,kernel,pad,cycles,redirects,ba,jumps\n')
        for row in out: fo.write(','.join(map(str, row)) + '\n')
    print(f'wrote wait0_rqmul_align.csv: {len(out)} runs, every rebuilt binary reproduces its collected cycle count')
    sys.exit(0)

ALIGN = {}
if os.path.exists('wait0_rqmul_align.csv'):
    for r in csv.DictReader(open('wait0_rqmul_align.csv')): ALIGN[(int(r['mode']), r['family'], r['shape'], r['kernel'], int(r['pad']))] = (int(r['ba']), int(r['jumps']))

def outs(f, s): return FAM[f][3](*map(int, s.split('x')))
def shapley(cyc):
    val = lambda S: math.log(cyc[(0, 0, 0)] / cyc[S]); out = []
    for i in range(3):
        tot = 0.0
        for perm in itertools.permutations(range(3)):
            S = [0, 0, 0]
            for j in perm[:perm.index(i)]: S[j] = 1
            S0 = tuple(S); S[i] = 1; tot += val(tuple(S)) - val(S0)
        out.append(math.exp(tot / 6))
    return out

# 1. checksums and the cycle model
bad = 0; res = []; nmodel = 0
for (m, f, p), d in DATA.items():
    for (s, k), v in d.items():
        if v['chk'] != reference(f, s, m): bad += 1; print('checksum mismatch', m, f, p, s, k, v['chk'])
        if (m, f, s, k, p) in ALIGN:
            ba, j = ALIGN[(m, f, s, k, p)]; mulh = outs(f, s) if m == 2 else 0
            pred = v['instr'] + 2 * v['brtaken'] + v['ldstall'] + v['split'] + ba + j + 4 * mulh
            res.append((v['cycles'] - pred) / v['cycles']); nmodel += 1
            if v['cycles'] != pred: print('model residual', m, f, p, s, k, v['cycles'] - pred)
runs = sum(len(d) for d in DATA.values())
print(f'# Requantisation with a real multiplier (R12)\n\n{runs} runs; checksum mismatches against requant_mul_ref.py: {bad}')
if res: print(f'Eq. 1 with the mulh term (4 cycles each): {nmodel} runs, exact {sum(1 for r in res if r == 0)}, max |residual| {max(abs(r) for r in res):.3%}')
else: print('Eq. 1 not checked: run with --align first')

# 2. speedups and Shapley values
best = lambda m, f, s, k: min(DATA[(m, f, 0)][(s, k)]['cycles'], DATA[(m, f, 1)][(s, k)]['cycles'])
DEF = {'dw3': (('wait0_decomp', 'scalar_asm_rv'), ('wait0_eqrequant', 'scalar_O3'), ('wait0_pair_dw3', 'simd_pair0_asm_xp_clip')),
       'dw5': (('wait0_dw5os', 'dw5_os_asm_rv'), ('wait0_dw5', 'dw5_C_O3'), ('wait0_clip_dw5', 'dw5_simd_xp_clip')),
       'pw': (('wait0_pw', 'pw_asm_rv'), ('wait0_pw', 'pw_C_O3'), ('wait0_clip_pw', 'pw_simd_asm_xp_clip'))}   # the paper's power-of-two shift
def dbest(base, k, s): return min(load(f'{base}_pad{p}.csv')[(s, k)]['cycles'] for p in (0, 1))
print('\n| mode | family | shape | hand scalar | -O3 | full Xpulp, clip | full Xpulp, fused | vs stronger baseline: shift (paper) / clip / fused | Shapley dp / ctl / clip, clip cells | fused cells | extra cycles per output: hand scalar / full Xpulp clip / fused |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for m in (1, 2):
    for f, (sc, simds, o3k, _) in FAM.items():
        for s in [k[0] for k in DATA[(m, f, 0)] if k[1] == sc + '_rv']:
            simd = simds[0]   # the paper's grid: unaligned SIMD for 3x3
            hand = best(m, f, s, sc + '_rv'); o3 = best(m, f, s, o3k); base = min(hand, o3)
            row = []
            for cl in ('_clip', '_clipf'):
                cyc = {(0, 0, 0): hand, (0, 1, 0): best(m, f, s, sc + '_xp'), (1, 0, 0): best(m, f, s, simd + '_rv'), (1, 1, 0): best(m, f, s, simd + '_xp'),
                       (0, 0, 1): best(m, f, s, sc + '_rv' + cl), (0, 1, 1): best(m, f, s, sc + '_xp' + cl), (1, 0, 1): best(m, f, s, simd + '_rv' + cl), (1, 1, 1): best(m, f, s, simd + '_xp' + cl)}
                row.append((cyc[(1, 1, 1)], shapley(cyc)))
            (hb, hk), (ob, ok), (fb, fk) = DEF[f]; dh, do, df = dbest(hb, hk, s), dbest(ob, ok, s), dbest(fb, fk, s); n = outs(f, s)
            print(f"| {m} | {NAMES[f]} | {s} | {hand:,} | {o3:,} | {row[0][0]:,} | {row[1][0]:,} | {min(dh, do)/df:.2f}x / {base/row[0][0]:.2f}x / {base/row[1][0]:.2f}x | "
                  f"{' / '.join(f'{x:.2f}' for x in row[0][1])} | {' / '.join(f'{x:.2f}' for x in row[1][1])} | {(hand-dh)/n:.2f} / {(row[0][0]-df)/n:.2f} / {(row[1][0]-df)/n:.2f} |")
