#!/usr/bin/env python3
"""One depthwise-separable block on real MobileNetV1 data (Conv2d_1 depthwise ->
pointwise, 16 channels, 16x16 -> 14x14 -> 16 outputs): stage composition, the
layout transform, and fusion by strided store. From results/wait0_block_pad{0,1}.csv.
Run from results/."""
import csv, os, collections
def load(fn):
    d = collections.OrderedDict()
    for r in csv.DictReader(l for l in open(fn) if not l.startswith('DONE')):
        d.setdefault(r['kernel'], {})[r['event']] = int(r['value']); d[r['kernel']]['chk'] = r['chk']
    for v in d.values():
        v['instr'] = v['ev1']; v['ldstall'] = v['ev2']; v['loads'] = v['ev5']; v['brtaken'] = v['ev9']
        v['split'] = v['dread'] - v['loads']; v['pred'] = v['instr'] + 2 * v['brtaken'] + v['ldstall'] + v['split']; v['resid'] = v['cycles'] - v['pred']
    return d
P = {p: load(f'wait0_block_pad{p}.csv') for p in (0, 1)}
# review round R13: the SIMD and full-Xpulp variants use the paired-output depthwise kernel (block.c -DBLOCK_PAIR=1,
# wait0_block_pair_pad*.csv); the C rows stay in wait0_block. Their B_a and J come from align_other.py.
PAIRED = os.path.exists('wait0_block_pair_pad0.csv')
if PAIRED:
    for _p in (0, 1): P[_p].update(load(f'wait0_block_pair_pad{_p}.csv'))
try:   # the branch-target alignment term Ba and the jump term J, measured per run by align_term.py
    _A = {(r['shape'], r['kernel'], int(r['pad'])): int(r['ba']) for r in csv.DictReader(open('wait0_align.csv'))}
    _J = {(r['shape'], r['kernel'], int(r['pad'])): int(r['jumps']) for r in csv.DictReader(open('wait0_align.csv'))}   # J: one cycle per jump
    if PAIRED:   # the paired block's rows override the old SIMD rows' terms
        for r in csv.DictReader(open('wait0_align_other.csv')):
            if r['dataset'] == 'wait0_block_pair': _A[(r['shape'], r['kernel'], int(r['pad']))] = int(r['ba']); _J[(r['shape'], r['kernel'], int(r['pad']))] = int(r['jumps'])
except FileNotFoundError:
    _A = {}; _J = {}
for _p in (0, 1):
    for _k, _v in P[_p].items():   # runs are keyed by kernel only here
        _v['ba'] = _A.get(('16x16x16', _k, _p), 0); _v['j'] = _J.get(('16x16x16', _k, _p), 0); _v['pred'] += _v['ba'] + _v['j']; _v['resid'] = _v['cycles'] - _v['pred']
best = lambda k: min(P[0][k], P[1][k], key=lambda v: v['cycles'])
names = {'blk_C_O3': 'C -O3, transform', 'blk_C_O3_fused': 'C -O3, fused store', 'blk_simd_rv': 'SIMD asm, RV32IMC ctrl, transform', 'blk_simd_rv_fused': 'SIMD asm, RV32IMC ctrl, fused',
         'blk_simd_xp': 'SIMD + hw loops, transform', 'blk_simd_xp_fused': 'SIMD + hw loops, fused', 'blk_full': 'full Xpulp (+ clip), transform', 'blk_full_fused': 'full Xpulp (+ clip), fused'}
MACS = 16 * 14 * 14 * 9 + 196 * 16 * 16
print(f"MACs: depthwise {16*14*14*9:,} + pointwise {196*16*16:,} = {MACS:,}\n")
# every column but the first cycle pair comes from the run at the better alignment (review round R12: they were from pad 0)
print("| block variant | cycles (pad 0 / pad 1) | cycles/MAC | better pad | instructions | data reads | data writes | taken branches | load-use stalls | split loads | Ba | J | model residual | checksum (pw) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k in P[0]:
    a, b = P[0][k], P[1][k]; v = best(k); bp = 0 if v is a else 1
    print(f"| {names[k]} | {a['cycles']:,} / {b['cycles']:,} | {v['cycles']/MACS:.2f} | {bp} | {v['instr']:,} | {v['dread']:,} | {v['dwrite']:,} | {v['brtaken']:,} | {v['ldstall']:,} | {v['split']:,} | {v['ba']:,} | {v['j']:,} | {v['resid']:+,} | {v['chk']} |")
c = lambda k: best(k)['cycles']
print("\n| quantity | value |\n|---|---|")
print(f"| layout transform, scalar C, cost in cycles (C -O3 block) | {c('blk_C_O3')-c('blk_C_O3_fused'):,} = {(c('blk_C_O3')-c('blk_C_O3_fused'))/c('blk_C_O3'):.1%} of that block |")
print(f"| layout transform cost in the full-Xpulp block | {c('blk_full')-c('blk_full_fused'):,} = {(c('blk_full')-c('blk_full_fused'))/c('blk_full'):.1%} of that block |")
print(f"| full Xpulp fused vs C -O3 with transform | {c('blk_C_O3')/c('blk_full_fused'):.2f}x |")
print(f"| full Xpulp fused vs C -O3 fused | {c('blk_C_O3_fused')/c('blk_full_fused'):.2f}x |")
print(f"| full Xpulp with transform vs C -O3 with transform | {c('blk_C_O3')/c('blk_full'):.2f}x |")
print(f"| datapath only (SIMD asm, RV32IMC ctrl, fused) vs C -O3 fused | {c('blk_C_O3_fused')/c('blk_simd_rv_fused'):.2f}x |")
print(f"| + hardware loops | {c('blk_simd_rv_fused')/c('blk_simd_xp_fused'):.2f}x |")
print(f"| + clip | {c('blk_simd_xp_fused')/c('blk_full_fused'):.2f}x |")
print(f"| layout transform cost at a fixed alignment, pad 0 / pad 1: C -O3 | {P[0]['blk_C_O3']['cycles']-P[0]['blk_C_O3_fused']['cycles']:,} / {P[1]['blk_C_O3']['cycles']-P[1]['blk_C_O3_fused']['cycles']:,} |")
print(f"| same, SIMD asm RV32IMC ctrl / SIMD + hw loops / full Xpulp | {P[0]['blk_simd_rv']['cycles']-P[0]['blk_simd_rv_fused']['cycles']:,} / {P[1]['blk_simd_rv']['cycles']-P[1]['blk_simd_rv_fused']['cycles']:,} ; {P[0]['blk_simd_xp']['cycles']-P[0]['blk_simd_xp_fused']['cycles']:,} / {P[1]['blk_simd_xp']['cycles']-P[1]['blk_simd_xp_fused']['cycles']:,} ; {P[0]['blk_full']['cycles']-P[0]['blk_full_fused']['cycles']:,} / {P[1]['blk_full']['cycles']-P[1]['blk_full_fused']['cycles']:,} |")
print(f"| fusion's cost in the C -O3 block beyond the hardware-loop transform cost (better alignments) | {(c('blk_full')-c('blk_full_fused'))-(c('blk_C_O3')-c('blk_C_O3_fused')):,} cycles |")
# standalone stages on the block's data, better alignment: depthwise full Xpulp (dwconv_simd_asm.c 43,080; with the paired
# kernel, review round R13, dwconv_simd_pair_asm.c 27,448: -DREAL_DATA=1 -DREAL_HDR=real/block_16x16x16_16.h -DCH=16 -DH=16 -DW=16)
# and pointwise full Xpulp 37,049
DW_ALONE = 27448 if PAIRED else 43080
print(f"| fused full-Xpulp block vs sum of standalone stages ({DW_ALONE:,} + 37,049) | {c('blk_full_fused') - DW_ALONE - 37049:+,} cycles |")
