#!/usr/bin/env python3
"""Review round R15: a bit-exact layer. MobileNetV1's Conv2d_3_depthwise with TFLite's uint8 requantisation.

Data: sw/real/bx_dw3_<C>x<H>x<W>.h (sw/real/gen_bitexact.py: the layer's input, weights and biases, TFLite's Q31
multiplier and shift, and the reference interpreter's own outputs) built with -DREQUANT_TFL=1 (sw/requant.h: bias add,
TFLite's SaturatingRoundingDoublingHighMul and RoundingDivideByPOT, ReLU6 clamp; 17 instructions, one of them a mulh, before
the clamp). Every kernel compares its outputs with the interpreter's and reports the count of differing outputs on
AUX, collected as the 'mismatch' row of results/wait0_bx_dw3_pad{0,1}.csv (harness/collect_wait0.sh, MISMATCH_ROW=1).
Kernels: -O3 C, the hand-written scalar kernel and the paired-output SIMD kernel in its split (pair0) and merge (pair1)
forms, each over the 2x2 grid of loop control x clip.
Review round R17: results/wait0_bxf_dw3_pad{0,1}.csv, the clip cells (_clipf) with RoundingDivideByPOT as Xpulp's
cv.addRN (-DREQUANT_CLIP=1 -DRQ_FUSE=1; still bit-exact, see sw/requant.h), the fused form of the scheme.

  --align   rebuild every binary as the collect stage does, assert it reproduces the collected cycle count, run it
            with --redir-pc and count Ba (align_term.py's rule A) and J; writes wait0_bx_align.csv.
  (default) mismatches and checksums; Eq. 1 with the mulh term (four cycles beyond the instruction per mulh, one
            mulh per output); speedups over the stronger of the hand kernel and -O3; Shapley values over the 2^3 grid;
            the same quantities for the paper's power-of-two shift on synthetic data at the same shape.
Run from results/."""
import csv, collections, itertools, math, os, re, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RISCV_BIN = os.environ.get('RISCV_BIN', '/opt/riscv/bin')
GCC = f'{RISCV_BIN}/riscv32-unknown-elf-gcc'; OBJCOPY = f'{RISCV_BIN}/riscv32-unknown-elf-objcopy'; OBJDUMP = f'{RISCV_BIN}/riscv32-unknown-elf-objdump'
SIM = f'{ROOT}/harness/obj_pulp/Vcv32e40p_core'
XP = '-DXPULP_CTRL=1'; CL = '-DREQUANT_CLIP=1'; T = '-DREQUANT_TFL=1'; PS = 'sw/dwconv_simd_pair_asm.c'

def cflags(k):
    """source and cflags of a collected kernel name, as paper/../reproduce.sh's collect stage builds it"""
    if k == 'scalar_O3': return 'sw/dwconv_opt.c', f'-O3 {T}'
    m = re.fullmatch(r'(scalar_asm|simd_pair(\d)_asm)_(rv|xp)(_clipf|_clip)?', k)
    src = 'sw/dwconv_asm.c' if m[1] == 'scalar_asm' else PS
    return src, ' '.join(x for x in ('-O2', f'-DPAIR_MERGE={m[2]}' if m[2] else '', XP if m[3] == 'xp' else '', {'_clip': CL, '_clipf': f'{CL} -DRQ_FUSE=1'}.get(m[4], ''), T) if x)

def load(fn):
    d = collections.OrderedDict()
    for r in csv.DictReader(l for l in open(fn) if not l.startswith('DONE')):
        assert r['value'].isdigit(), (fn, r)   # BUILDFAIL / RUNFAIL / HWLOOPFAIL rows, or a missing AUX word, stop the analysis
        d.setdefault((r['shape'], r['kernel']), {})[r['event']] = int(r['value']); d[(r['shape'], r['kernel'])]['chk'] = int(r['chk'])
    for v in d.values():
        if 'ev1' in v: v['pred4'] = v['ev1'] + 2 * v['ev9'] + v['ev2'] + (v['dread'] - v['ev5'])
    return d
def shape_defs(s): return ['-DCH=%s' % s.split('x')[0], '-DH=%s' % s.split('x')[1], '-DW=%s' % s.split('x')[2]]
def outs(s): c, h, w = map(int, s.split('x')); return c * (h - 2) * (w - 2)
def instr_len(elf):
    ln = {}
    for l in subprocess.run([OBJDUMP, '-d', elf], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s', l)
        if m: ln[int(m[1], 16)] = len(m[2]) // 2
    return ln
DATA = {p: {**load(f'wait0_bx_dw3_pad{p}.csv'), **load(f'wait0_bxf_dw3_pad{p}.csv')} for p in (0, 1)}   # R17: + the fused clip cells

if '--align' in sys.argv:
    tmp = tempfile.mkdtemp(prefix='bx_'); out = []
    for p, d in DATA.items():
        for (s, k), v in d.items():
            src, cf = cflags(k); elf = f'{tmp}/x.elf'
            subprocess.run([GCC, '-I', 'sw', '-march=rv32imc', '-mabi=ilp32', '-nostdlib', '-nostartfiles', *cf.split(), f'-DCODE_PAD={p}', '-DREAL_DATA=1', f'-DREAL_HDR=real/bx_dw3_{s}.h', *shape_defs(s), '-T', 'sw/link.ld', 'sw/crt0.S', src, '-o', elf], cwd=ROOT, check=True, capture_output=True)
            subprocess.run([OBJCOPY, '-O', 'binary', elf, f'{tmp}/x.bin'], check=True)
            with open(f'{tmp}/x.hex', 'w') as h: subprocess.run(['python3', 'sw/bin2hex.py', f'{tmp}/x.bin'], cwd=ROOT, check=True, stdout=h)
            r = subprocess.run([SIM, '--hex', f'{tmp}/x.hex', '--cycles', '50000000', '--wait', '0', '--redir-pc', f'{tmp}/redirpc.txt'], capture_output=True, text=True, check=True).stdout
            cyc = int(re.search(r'MEASURED (\d+)', r)[1]); jumps = int(re.search(r'\bev7=(\d+)', r)[1])
            assert cyc == v['cycles'], (s, k, p, cyc, v['cycles'])   # the rebuilt binary reproduces the collected count
            ln = instr_len(elf); ba = 0; nred = 0
            for l in open(f'{tmp}/redirpc.txt'):
                t, n = l.split(); t = int(t, 16); n = int(n); nred += n
                assert t in ln, (k, hex(t))
                if t % 4 == 2 and ln[t] == 4: ba += n
            if XP not in cf: assert nred == v['ev9'] + jumps, (s, k, p, nred, v['ev9'], jumps)   # no hardware loops: redirects = taken branches + jumps
            # the counters do not count mulh; the static count in the binary is recorded for reference (Eq. 1 below assumes one per output)
            nm = sum(1 for l in subprocess.run([OBJDUMP, '-d', elf], capture_output=True, text=True, check=True).stdout.splitlines() if re.search(r'\tmulh\s', l))
            out.append((s, k, p, cyc, v['pred4'], ba, jumps, nm))
    with open('wait0_bx_align.csv', 'w') as fo:
        fo.write('shape,kernel,pad,cycles,pred4,ba,jumps,mulh_static\n')
        for row in out: fo.write(','.join(map(str, row)) + '\n')
    print(f'wrote wait0_bx_align.csv: {len(out)} runs, every rebuilt binary reproduces its collected cycle count')
    sys.exit(0)

# 1. bit-exactness: every run's outputs equal the interpreter's, and its checksum equals the header's
ref = {}
for s in {k[0] for k in DATA[0]}:
    ref[s] = int(re.search(r'#define REAL_CHECKSUM (\d+)', open(f'{ROOT}/sw/real/bx_dw3_{s}.h').read())[1])
bad = [(p, s, k, v['mismatch'], v['chk']) for p, d in DATA.items() for (s, k), v in d.items() if v['mismatch'] != 0 or v['chk'] != ref[s]]
runs = sum(len(d) for d in DATA.values())
print(f'# A bit-exact layer (R15): MobileNetV1 Conv2d_3_depthwise, TFLite requantisation\n')
print(f'{runs} runs ({len(DATA[0]) // 4} kernels, fused cells included, 4 shapes, 2 code alignments); outputs compared with the TFLite reference interpreter: '
      f'{sum(outs(s) for d in DATA.values() for (s, k) in d):,} outputs, {sum(v["mismatch"] for d in DATA.values() for v in d.values())} differ; '
      f'runs with a mismatch or a checksum other than the header\'s: {len(bad)}')
for b in bad: print('  !!', b)

# 2. the cycle model
if os.path.exists('wait0_bx_align.csv'):
    res = []
    for r in csv.DictReader(open('wait0_bx_align.csv')):
        s, k, p = r['shape'], r['kernel'], int(r['pad']); v = DATA[p][(s, k)]
        assert int(r['cycles']) == v['cycles']
        pred = v['pred4'] + int(r['ba']) + int(r['jumps']) + 4 * outs(s); res.append(v['cycles'] - pred)
        if v['cycles'] != pred: print('inexact:', s, k, 'pad', p, 'residual', v['cycles'] - pred)
    mx = max(abs(x) / DATA[int(r['pad'])][(r['shape'], r['kernel'])]['cycles'] for x, r in zip(res, csv.DictReader(open('wait0_bx_align.csv'))))
    e4 = [abs(DATA[int(r['pad'])][(r['shape'], r['kernel'])]['cycles'] - int(r['pred4'])) / DATA[int(r['pad'])][(r['shape'], r['kernel'])]['cycles'] for r in csv.DictReader(open('wait0_bx_align.csv'))]
    print(f'Eq. 1 + 4 cycles per mulh (one mulh per output): {len(res)} runs, exact {sum(1 for x in res if x == 0)}, max |residual| {mx:.3%}; '
          f'the four terms alone, without B_a, J and the mulh term, are off by up to {max(e4):.2%}')
else:
    print('Eq. 1 not checked: run with --align first')

# 3. speedups and Shapley values (each kernel at its better code alignment, as in the paper)
def best(s, k): return min(DATA[p][(s, k)]['cycles'] for p in (0, 1))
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
def grid(get, s, simd):
    return {(0, 0, 0): get(s, 'scalar_asm_rv'), (0, 1, 0): get(s, 'scalar_asm_xp'), (1, 0, 0): get(s, simd + '_rv'), (1, 1, 0): get(s, simd + '_xp'),
            (0, 0, 1): get(s, 'scalar_asm_rv_clip'), (0, 1, 1): get(s, 'scalar_asm_xp_clip'), (1, 0, 1): get(s, simd + '_rv_clip'), (1, 1, 1): get(s, simd + '_xp_clip')}
# the same layer, kernels and flags with the paper's power-of-two shift: real data (wait0_real_dw3, wait0_clip_real_dw3,
# wait0_pair_real_dw3; the same unsigned path, with inputs from the default XNNPACK interpreter rather than the reference
# kernels) and synthetic data (clip_model.py's 3x3 grid, the paper's headline)
def merged(*bases):
    d = {}
    for base in bases:
        for p in (0, 1):
            for key, v in load(f'{base}_pad{p}.csv').items(): d.setdefault(key, []).append(v['cycles'])
    return lambda s, k: min(d[(s, k)])
rbest = merged('wait0_real_dw3', 'wait0_clip_real_dw3', 'wait0_pair_real_dw3')
pbest = merged('wait0_decomp', 'wait0_clip_dw3', 'wait0_pair_dw3', 'wait0_eqrequant')
KERN = ['scalar_O3'] + [f'{b}_{c}' for b in ('scalar_asm', 'simd_pair0_asm', 'simd_pair1_asm') for c in ('rv', 'xp', 'rv_clip', 'xp_clip')]

print('\n| shape | outputs | -O3 | hand scalar | full Xpulp, split | full Xpulp, merge | speedup vs stronger baseline: split / merge | cycles per MAC, split | Shapley dp / ctl / clip | '
      'real data, shift: speedup / Shapley | synthetic, shift (paper): speedup |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
SUM = {}
for s in [k[0] for k in DATA[0] if k[1] == 'scalar_O3']:
    o3, hand = best(s, 'scalar_O3'), best(s, 'scalar_asm_rv'); base = min(o3, hand)
    f0, f1 = best(s, 'simd_pair0_asm_xp_clip'), best(s, 'simd_pair1_asm_xp_clip')
    sh = shapley(grid(best, s, 'simd_pair0_asm'))
    rb = min(rbest(s, 'scalar_O3'), rbest(s, 'scalar_asm_rv')); rsh = shapley(grid(rbest, s, 'simd_pair0_asm'))
    pb = min(pbest(s, 'scalar_O3'), pbest(s, 'scalar_asm_rv'))
    delta = {k: (best(s, k) - rbest(s, k)) / outs(s) for k in KERN}   # cycles per output the bit-exact scheme adds over the shift
    SUM[s] = dict(sp=base / f0, spm=base / f1, sh=sh, rsp=rb / rbest(s, 'simd_pair0_asm_xp_clip'), rsh=rsh, psp=pb / pbest(s, 'simd_pair0_asm_xp_clip'), delta=delta)
    print(f"| {s} | {outs(s):,} | {o3:,} | {hand:,} | {f0:,} | {f1:,} | {base / f0:.2f}x / {base / f1:.2f}x | {f0 / (9 * outs(s)):.2f} | "
          f"{' / '.join(f'{x:.2f}' for x in sh)} | {SUM[s]['rsp']:.2f}x / {' / '.join(f'{x:.2f}' for x in rsh)} | {SUM[s]['psp']:.2f}x |")
V = SUM.values(); rng = lambda f: f'{min(f(v) for v in V):.2f} to {max(f(v) for v in V):.2f}'
print(f"\nfull Xpulp (split) over the stronger baseline: {rng(lambda v: v['sp'])}x; merge form: {rng(lambda v: v['spm'])}x; "
      f"with the shift on the same real data {rng(lambda v: v['rsp'])}x; on synthetic data (the paper's headline) {rng(lambda v: v['psp'])}x")
print(f"the shift's speedup over the bit-exact one, same real data: {rng(lambda v: v['rsp'] / v['sp'])}x")
print(f"Shapley values, bit-exact: datapath {rng(lambda v: v['sh'][0])}, control {rng(lambda v: v['sh'][1])}, clip {rng(lambda v: v['sh'][2])}; "
      f"clip above control at every shape: {all(v['sh'][2] > v['sh'][1] for v in V)}")
print(f"cycles per output the bit-exact scheme adds over the shift (same real data, same kernel): "
      + '; '.join(f"{k} {rng(lambda v, k=k: v['delta'][k])}" for k in KERN))

# 4. review round R17: the fused form, RoundingDivideByPOT as cv.addRN in the clip cells (bit-exact, sw/requant.h)
def gridf(get, s, simd):
    g = grid(get, s, simd)
    for key, k in (((0, 0, 1), 'scalar_asm_rv_clipf'), ((0, 1, 1), 'scalar_asm_xp_clipf'), ((1, 0, 1), simd + '_rv_clipf'), ((1, 1, 1), simd + '_xp_clipf')): g[key] = get(s, k)
    return g
print('\n| shape | full Xpulp, fused: split | merge | speedup vs stronger baseline: split / merge | cycles per MAC, split | Shapley dp / ctl / clip, fused | cycles per output cv.addRN saves: hand clip / full Xpulp |')
print('|---|---|---|---|---|---|---|')
for s, v in SUM.items():
    base = min(best(s, 'scalar_O3'), best(s, 'scalar_asm_rv')); g0, g1 = best(s, 'simd_pair0_asm_xp_clipf'), best(s, 'simd_pair1_asm_xp_clipf')
    shf = shapley(gridf(best, s, 'simd_pair0_asm'))
    v.update(fsp=base / g0, fspm=base / g1, fsh=shf, fsave=(best(s, 'simd_pair0_asm_xp_clip') - g0) / outs(s), hsave=(best(s, 'scalar_asm_rv_clip') - best(s, 'scalar_asm_rv_clipf')) / outs(s))
    print(f"| {s} | {g0:,} | {g1:,} | {base / g0:.2f}x / {base / g1:.2f}x | {g0 / (9 * outs(s)):.2f} | {' / '.join(f'{x:.2f}' for x in shf)} | {v['hsave']:.2f} / {v['fsave']:.2f} |")
print(f"\nfused form, full Xpulp (split) over the stronger baseline: {rng(lambda v: v['fsp'])}x (merge {rng(lambda v: v['fspm'])}x); "
      f"cv.addRN saves {rng(lambda v: v['fsave'])} cycles per output on full Xpulp; the shift's speedup over the fused bit-exact one: {rng(lambda v: v['rsp'] / v['fsp'])}x")
print(f"Shapley values, fused: datapath {rng(lambda v: v['fsh'][0])}, control {rng(lambda v: v['fsh'][1])}, clip {rng(lambda v: v['fsh'][2])}; "
      f"clip above control at every shape: {all(v['fsh'][2] > v['fsh'][1] for v in V)}")
