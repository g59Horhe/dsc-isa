#!/usr/bin/env python3
"""Review round R12: Eq. 1 on the zero-wait CV32E40P sets the paper does not check it on.

The sets: the Zbb-style saturation grid, C at -Os, the not-taken-branch saturation kernels, every real-data set
(branch-free, clip, Zbb and branch forms) and the synthetic data pushed through the unsigned real-data path.
For each run this rebuilds the binary exactly as reproduce.sh's collect stage does (kernel lists copied from it),
asserts it reproduces the committed cycle count, runs it with --redir-pc and counts Ba (align_term.py's rule A:
a redirect whose target is a 32-bit instruction at an address 2 mod 4) and J (jumps, ev7). Then
cycles = I + 2 Bt + Slu + Asplit + Ba + J, with every coefficient as in the paper. Writes wait0_align_other.csv.
  --model   only report from wait0_align_other.csv, without rebuilding.
Run from results/."""
import csv, collections, os, re, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RISCV_BIN = os.environ.get('RISCV_BIN', '/opt/riscv/bin')
GCC = f'{RISCV_BIN}/riscv32-unknown-elf-gcc'; OBJCOPY = f'{RISCV_BIN}/riscv32-unknown-elf-objcopy'; OBJDUMP = f'{RISCV_BIN}/riscv32-unknown-elf-objdump'
SIM = f'{ROOT}/harness/obj_pulp/Vcv32e40p_core'
DW = ['8x16x16', '16x16x16', '8x32x32', '32x8x8']; PW = ['16x16x8x8', '8x8x16x16', '16x32x8x8', '16x16x16x16']
XP = '-DXPULP_CTRL=1'; CL = '-DREQUANT_CLIP=1'; ZB = '-DREQUANT_ZBB=1'; BR = '-DREQUANT_BRANCH=1'
def K(spec): return {n: (s, f.replace('+', ' ')) for n, s, f in (x.split('|') for x in spec.split())}
K_DEC_CLIP = K(f"scalar_asm_rv_clip|sw/dwconv_asm.c|-O2+{CL} scalar_asm_xp_clip|sw/dwconv_asm.c|-O2+{XP}+{CL} simd_unal_asm_rv_clip|sw/dwconv_simd_asm.c|-O2+{CL} simd_unal_asm_xp_clip|sw/dwconv_simd_asm.c|-O2+{XP}+{CL} simd_al_asm_rv_clip|sw/dwconv_simd_al_asm.c|-O2+{CL} simd_al_asm_xp_clip|sw/dwconv_simd_al_asm.c|-O2+{XP}+{CL}")
K_PW_CLIP = K(f"pw_asm_rv_clip|sw/pwconv_asm.c|-O2+{CL} pw_asm_xp_clip|sw/pwconv_asm.c|-O2+{XP}+{CL} pw_simd_asm_rv_clip|sw/pwconv_simd_asm.c|-O2+{CL} pw_simd_asm_xp_clip|sw/pwconv_simd_asm.c|-O2+{XP}+{CL}")
K_REAL_DW3 = K(f"scalar_O3|sw/dwconv_opt.c|-O3 scalar_asm_rv|sw/dwconv_asm.c|-O2 scalar_asm_xp|sw/dwconv_asm.c|-O2+{XP} simd_unal_asm_rv|sw/dwconv_simd_asm.c|-O2 simd_unal_asm_xp|sw/dwconv_simd_asm.c|-O2+{XP} simd_al_asm_rv|sw/dwconv_simd_al_asm.c|-O2 simd_al_asm_xp|sw/dwconv_simd_al_asm.c|-O2+{XP}")
K_REAL_PW = K(f"pw_C_O3|sw/pwconv.c|-O3 pw_asm_rv|sw/pwconv_asm.c|-O2 pw_asm_xp|sw/pwconv_asm.c|-O2+{XP} pw_simd_asm_rv|sw/pwconv_simd_asm.c|-O2 pw_simd_asm_xp|sw/pwconv_simd_asm.c|-O2+{XP}")
Z3 = K(f"scalar_asm_rv|sw/dwconv_asm.c|-O2+{ZB} scalar_asm_xp|sw/dwconv_asm.c|-O2+{XP}+{ZB} simd_unal_asm_rv|sw/dwconv_simd_asm.c|-O2+{ZB} simd_unal_asm_xp|sw/dwconv_simd_asm.c|-O2+{XP}+{ZB} simd_al_asm_rv|sw/dwconv_simd_al_asm.c|-O2+{ZB} simd_al_asm_xp|sw/dwconv_simd_al_asm.c|-O2+{XP}+{ZB}")
ZP = K(f"pw_asm_rv|sw/pwconv_asm.c|-O2+{ZB} pw_asm_xp|sw/pwconv_asm.c|-O2+{XP}+{ZB} pw_simd_asm_rv|sw/pwconv_simd_asm.c|-O2+{ZB} pw_simd_asm_xp|sw/pwconv_simd_asm.c|-O2+{XP}+{ZB}")
B3 = K(f"scalar_asm_rv|sw/dwconv_asm.c|-O2+{BR} simd_unal_asm_rv|sw/dwconv_simd_asm.c|-O2+{BR} simd_al_asm_rv|sw/dwconv_simd_al_asm.c|-O2+{BR}")
BP = K(f"pw_asm_rv|sw/pwconv_asm.c|-O2+{BR} pw_simd_asm_rv|sw/pwconv_simd_asm.c|-O2+{BR}")
R3, RP = 'real/dw3', 'real/pw'
# review round R13: the paired-output 3x3 SIMD kernels (sw/dwconv_simd_pair_asm.c), split (0) and merge (1) forms
PS = 'sw/dwconv_simd_pair_asm.c'
def KP(extra='', clip=True):
    d = {}
    for m in (0, 1):
        for ctl, xf in (('rv', ''), ('xp', XP)):
            d[f'simd_pair{m}_asm_{ctl}'] = (PS, ' '.join(f'-O2 -DPAIR_MERGE={m} {xf} {extra}'.split()))
            if clip: d[f'simd_pair{m}_asm_{ctl}_clip'] = (PS, ' '.join(f'-O2 -DPAIR_MERGE={m} {xf} {CL} {extra}'.split()))
    return d
SETS = [  # (group, csv base, shapes, kernels, REAL_HDR_PREFIX)
  ('Zbb grid', 'wait0_zbb_dw3', DW, Z3, None),
  ('Zbb grid', 'wait0_zbb_dw5', DW, K(f"dw5_asm_rv|sw/dwconv5_asm.c|-O2+{ZB} dw5_asm_xp|sw/dwconv5_asm.c|-O2+{XP}+{ZB} dw5_simd_rv|sw/dwconv5_simd_asm.c|-O2+{ZB} dw5_simd_xp|sw/dwconv5_simd_asm.c|-O2+{XP}+{ZB} dw5_os_asm_rv|sw/dwconv5_os_asm.c|-O2+{ZB} dw5_os_asm_xp|sw/dwconv5_os_asm.c|-O2+{XP}+{ZB}"), None),
  ('Zbb grid', 'wait0_zbb_pw', PW, ZP, None),
  ('-Os', 'wait0_Os_dw', DW, K("scalar_Os|sw/dwconv_opt.c|-Os simd_unal_Os|sw/dwconv_simd.c|-Os simd_al_Os|sw/dwconv_simd_al.c|-Os dw5_C_Os|sw/dwconv5.c|-Os"), None),
  ('-Os', 'wait0_Os_pw', PW, K("pw_C_Os|sw/pwconv.c|-Os pw_simd_C_Os|sw/pwconv_simd.c|-Os"), None),
  ('branch saturation', 'wait0_branch_dw3', DW, B3, None),
  ('branch saturation', 'wait0_branch_dw5', DW, K(f"dw5_asm_rv|sw/dwconv5_asm.c|-O2+{BR} dw5_simd_rv|sw/dwconv5_simd_asm.c|-O2+{BR} dw5_os_asm_rv|sw/dwconv5_os_asm.c|-O2+{BR}"), None),
  ('branch saturation', 'wait0_branch_pw', PW, BP, None),
  ('real data', 'wait0_real_dw3', DW, K_REAL_DW3, R3), ('real data', 'wait0_real_pw', PW, K_REAL_PW, RP),
  ('real data', 'wait0_clip_real_dw3', DW, K_DEC_CLIP, R3), ('real data', 'wait0_clip_real_pw', PW, K_PW_CLIP, RP),
  ('real data', 'wait0_zbb_real_dw3', DW, Z3, R3), ('real data', 'wait0_zbb_real_pw', PW, ZP, RP),
  ('real data', 'wait0_branch_real_dw3', DW, B3, R3), ('real data', 'wait0_branch_real_pw', PW, BP, RP),
  ('synthetic as unsigned', 'wait0_syn_dw3', DW, K_REAL_DW3, 'real/syn_dw3'), ('synthetic as unsigned', 'wait0_syn_pw', PW, K_REAL_PW, 'real/syn_pw'),
  ('paired 3x3', 'wait0_pair_dw3', DW, KP(), None), ('paired 3x3', 'wait0_zbb_pair_dw3', DW, KP(ZB, clip=False), None),
  ('paired 3x3', 'wait0_pair_real_dw3', DW, KP(), R3),
  ('paired 3x3', 'wait0_branch_pair_dw3', DW, {f'simd_pair{m}_asm_rv': (PS, f'-O2 -DPAIR_MERGE={m} {BR}') for m in (0, 1)}, None),
  ('paired 3x3', 'wait0_block_pair', ['16x16x16'], {k: ('sw/block.c', f'-O2 -DBLOCK_SIMD=1 {x} -DBLOCK_PAIR=1 -DREAL_HDR=real/block_16x16x16_16.h'.replace('  ', ' ')) for k, x in (
      ('blk_simd_rv', ''), ('blk_simd_rv_fused', '-DBLOCK_FUSED=1'), ('blk_simd_xp', XP), ('blk_simd_xp_fused', f'{XP} -DBLOCK_FUSED=1'),
      ('blk_full', f'{XP} {CL}'), ('blk_full_fused', f'{XP} {CL} -DBLOCK_FUSED=1'))}, None),
  ('paired 3x3', 'wait0_branch_pair_real_dw3', DW, {f'simd_pair{m}_asm_rv': (PS, f'-O2 -DPAIR_MERGE={m} {BR}') for m in (0, 1)}, R3),
]
def load(fn):
    d = collections.OrderedDict()
    for r in csv.DictReader(l for l in open(fn) if not l.startswith('DONE')):
        assert r['value'].isdigit(), (fn, r)
        d.setdefault((r['shape'], r['kernel']), {})[r['event']] = int(r['value'])
    for v in d.values():
        v['pred4'] = v['ev1'] + 2 * v['ev9'] + v['ev2'] + (v['dread'] - v['ev5'])
    return d
def shape_defs(s):
    f = s.split('x')
    return ['-DCI=%s' % f[0], '-DCO=%s' % f[1], '-DH=%s' % f[2], '-DW=%s' % f[3]] if len(f) == 4 else ['-DCH=%s' % f[0], '-DH=%s' % f[1], '-DW=%s' % f[2]]
def instr_len(elf):
    ln = {}
    for l in subprocess.run([OBJDUMP, '-d', elf], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s', l)
        if m: ln[int(m[1], 16)] = len(m[2]) // 2
    return ln

if '--model' not in sys.argv:
    tmp = tempfile.mkdtemp(prefix='align_other_'); out = []
    for grp, base, shapes, kernels, real in SETS:
        P = {p: load(f'{base}_pad{p}.csv') for p in (0, 1)}
        for s in shapes:
            for k, (src, cf) in kernels.items():
                for p in (0, 1):
                    v = P[p][(s, k)]; elf = f'{tmp}/x.elf'
                    realf = ['-DREAL_DATA=1', f'-DREAL_HDR={real}_{s}.h'] if real else []
                    subprocess.run([GCC, '-I', 'sw', '-march=rv32imc', '-mabi=ilp32', '-nostdlib', '-nostartfiles', *cf.split(), f'-DCODE_PAD={p}', *realf, *shape_defs(s), '-T', 'sw/link.ld', 'sw/crt0.S', src, '-o', elf], cwd=ROOT, check=True, capture_output=True)
                    subprocess.run([OBJCOPY, '-O', 'binary', elf, f'{tmp}/x.bin'], check=True)
                    with open(f'{tmp}/x.hex', 'w') as h: subprocess.run(['python3', 'sw/bin2hex.py', f'{tmp}/x.bin'], cwd=ROOT, check=True, stdout=h)
                    r = subprocess.run([SIM, '--hex', f'{tmp}/x.hex', '--cycles', '50000000', '--wait', '0', '--redir-pc', f'{tmp}/redirpc.txt'], capture_output=True, text=True, check=True).stdout
                    cyc = int(re.search(r'MEASURED (\d+)', r)[1]); jumps = int(re.search(r'\bev7=(\d+)', r)[1])
                    assert cyc == v['cycles'], (base, s, k, p, cyc, v['cycles'])   # the rebuilt binary reproduces the committed count
                    ln = instr_len(elf); ba = 0; nred = 0
                    for l in open(f'{tmp}/redirpc.txt'):
                        t, n = l.split(); t = int(t, 16); n = int(n); nred += n
                        assert t in ln, (base, k, hex(t))
                        if t % 4 == 2 and ln[t] == 4: ba += n
                    if XP not in cf: assert nred == v['ev9'] + jumps, (base, s, k, p, nred, v['ev9'], jumps)   # no hardware loops: redirects = taken branches + jumps
                    out.append((grp, base, s, k, p, cyc, v['pred4'], ba, jumps))
    with open('wait0_align_other.csv', 'w') as fo:
        fo.write('group,dataset,shape,kernel,pad,cycles,pred4,ba,jumps\n')
        for row in out: fo.write(','.join(map(str, row)) + '\n')
    print(f'rebuilt {len(out)} binaries; every one reproduces its committed cycle count')

rows = list(csv.DictReader(open('wait0_align_other.csv')))
print('\n| set | runs | four terms: mean / max | Eq. 1: mean / max | exact |\n|---|---|---|---|---|')
groups = collections.OrderedDict()
for r in rows: groups.setdefault(r['group'], []).append(r)
groups['all'] = rows
for g, rs in groups.items():
    e4 = [abs(int(r['cycles']) - int(r['pred4'])) / int(r['cycles']) for r in rs]
    e6 = [abs(int(r['cycles']) - int(r['pred4']) - int(r['ba']) - int(r['jumps'])) / int(r['cycles']) for r in rs]
    print(f"| {g} | {len(rs)} | {sum(e4)/len(e4):.2%} / {max(e4):.2%} | {sum(e6)/len(e6):.3%} / {max(e6):.3%} | {sum(1 for x in e6 if x == 0)} / {len(rs)} |")
for r in rows:
    res = int(r['cycles']) - int(r['pred4']) - int(r['ba']) - int(r['jumps'])
    if res: print('inexact:', r['dataset'], r['shape'], r['kernel'], 'pad', r['pad'], 'residual', res)
