#!/usr/bin/env python3
"""Review round R12: listings of the measured inner loops for the supplementary material.

Builds each kernel exactly as the collectors do (GCC 16, -O2, headline shape, pad 0), disassembles it, decodes the
Xpulp instructions the kernels emit through .insn (encodings from sw/xpulp.h and sw/requant.h; binutils prints them
as raw words), and writes the loop bodies as verbatim LaTeX: for a hardware loop the cv.setup body, otherwise every
backward branch's range inside the kernel function.
Usage: listings.py OUTDIR   (paper_tables.py passes its GEN directory). Run from results/."""
import os, re, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RISCV_BIN = os.environ.get('RISCV_BIN', '/opt/riscv/bin')
GCC = f'{RISCV_BIN}/riscv32-unknown-elf-gcc'; OBJDUMP = f'{RISCV_BIN}/riscv32-unknown-elf-objdump'
ABI = 'zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split()
LISTINGS = [  # (file, caption key, source, cflags, function, shape defines)
  ('lst_unal_rv', 'sw/dwconv_simd_asm.c', '-O2', 'dwconv_simd_asm', '-DCH=8 -DH=16 -DW=16'),
  ('lst_unal_full', 'sw/dwconv_simd_asm.c', '-O2 -DXPULP_CTRL=1 -DREQUANT_CLIP=1', 'dwconv_simd_asm', '-DCH=8 -DH=16 -DW=16'),
  ('lst_al_full', 'sw/dwconv_simd_al_asm.c', '-O2 -DXPULP_CTRL=1 -DREQUANT_CLIP=1', 'dwconv_simd_al_asm', '-DCH=8 -DH=16 -DW=16'),
  ('lst_pair_full', 'sw/dwconv_simd_pair_asm.c', '-O2 -DXPULP_CTRL=1 -DREQUANT_CLIP=1', None, '-DCH=8 -DH=16 -DW=16'),   # review round R13
  ('lst_pairm_full', 'sw/dwconv_simd_pair_asm.c', '-O2 -DPAIR_MERGE=1 -DXPULP_CTRL=1 -DREQUANT_CLIP=1', None, '-DCH=8 -DH=16 -DW=16'),
  ('lst_dw5_os', 'sw/dwconv5_os_asm.c', '-O2', 'dwconv5_os', '-DCH=8 -DH=16 -DW=16'),
  ('lst_dw5_rw', 'sw/dwconv5_asm.c', '-O2', None, '-DCH=8 -DH=16 -DW=16'),
]
def sx(v, b): return v - (1 << b) if v >> (b - 1) & 1 else v
def decode(w):
    """the Xpulp encodings this study emits; None for anything else"""
    op = w & 0x7f; rd = w >> 7 & 31; f3 = w >> 12 & 7; rs1 = w >> 15 & 31; rs2 = w >> 20 & 31; f7 = w >> 25
    immi = sx(w >> 20, 12); imms = sx((w >> 25) << 5 | (w >> 7 & 31), 12); r = ABI
    if op == 0x0b and f3 in (0, 2, 4): return f"cv.{ {0: 'lb', 2: 'lw', 4: 'lbu'}[f3] } {r[rd]},({r[rs1]}),{immi}"
    if op == 0x2b and f3 in (0, 2) : return f"cv.{ {0: 'sb', 2: 'sw'}[f3] } {r[rs2]},({r[rs1]}),{imms}"
    if op == 0x2b and f3 == 4 and rd == 14: return f"cv.setup 0,{r[rs1]},{immi}   # hardware loop 0, {immi - 1} instructions"
    if op == 0x2b and f3 == 3 and f7 in (0x38, 0x39): return f"cv.clip{'u' if f7 == 0x39 else ''} {r[rd]},{r[rs1]},{rs2}"
    if op == 0x2b and f3 == 3 and f7 in (0x2d, 0x2b): return f"cv.{'max' if f7 == 0x2d else 'min'} {r[rd]},{r[rs1]},{r[rs2]}"
    if op == 0x7b and f3 == 1 and f7 in (0x44, 0x48, 0x50, 0x54): return f"cv.{ {0x44: 'dotusp', 0x48: 'dotsp', 0x50: 'sdotusp', 0x54: 'sdotsp'}[f7] }.b {r[rd]},{r[rs1]},{r[rs2]}"
    if op == 0x5b and f3 == 2 and f7 >> 5 == 2: return f"cv.addrn {r[rd]},{r[rs1]},{r[rs2]},{f7 & 31}"
    return None
def disasm(elf):
    out = []; fn = None
    for l in subprocess.run([OBJDUMP, '-d', '-M', 'no-aliases' if False else 'numeric', elf], capture_output=True, text=True, check=True).stdout.splitlines():
        m = re.match(r'^[0-9a-f]+ <(\w+)>:', l)
        if m: fn = m[1]; continue
        m = re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(.*)$', l)
        if not m: continue
        a = int(m[1], 16); w = int(m[2], 16); txt = re.sub(r'\s+', ' ', m[3]).strip()
        txt = re.sub(r'\bx(\d+)\b', lambda k: ABI[int(k[1])], txt)
        if txt.startswith('.insn'): txt = decode(w) or txt
        out.append((fn, a, len(m[2]) // 2, txt))
    return out
def loops(ins, fn):
    """the kernel's innermost loops: a hardware-loop body, or backward-branch ranges that contain a multiply or a dot
    product and no other such range (the kernels are inlined into main, so loops are found by content)"""
    for i, (_, a, n, t) in enumerate(ins):
        if t.startswith('cv.setup'):
            k = int(re.search(r',(-?\d+) ', t)[1]) - 1; yield ins[i + 1:i + 1 + k]
    if any(t.startswith('cv.setup') for *_, t in ins): return
    cands = []
    for i, (_, a, n, t) in enumerate(ins):
        m = re.match(r'(c\.)?b\w+ .*?([0-9a-f]+) <', t)
        if m and int(m[2], 16) < a:
            body = [x for x in ins if int(m[2], 16) <= x[1] <= a]
            init = any(re.match(r'srli \w+,\w+,0x10', x[3]) for x in body) and any(x[3].startswith('zext.b') for x in body)   # the data generator's rnd()
            if not init and any(re.match(r'(mul|cv\.s?dot)', x[3]) for x in body): cands.append(body)
    for b in cands:
        if not any(c is not b and b[0][1] <= c[0][1] and c[-1][1] <= b[-1][1] for c in cands): yield b
if __name__ == '__main__':
    outdir = sys.argv[1]; tmp = tempfile.mkdtemp(prefix='lst_')
    for name, src, cf, fn, shp in LISTINGS:
        elf = f'{tmp}/x.elf'
        subprocess.run([GCC, '-I', 'sw', '-march=rv32imc', '-mabi=ilp32', '-nostdlib', '-nostartfiles', *cf.split(), '-DCODE_PAD=0', *shp.split(), '-T', 'sw/link.ld', 'sw/crt0.S', src, '-o', elf], cwd=ROOT, check=True, capture_output=True)
        ins = disasm(elf)
        L = []
        for body in loops(ins, fn):
            if len(body) > 200: continue   # an outer loop that spans the whole kernel
            L.append(f'# loop, {len(body)} instructions')
            L += [f'{a:5x}:  {t}' for _, a, n, t in body]
        assert L, name
        with open(f'{outdir}/{name}.tex', 'w') as f: f.write('% generated by results/listings.py; do not edit\n\\begin{verbatim}\n' + '\n'.join(L) + '\n\\end{verbatim}\n')
        print(name, sum(1 for l in L if not l.startswith('#')), 'lines')
