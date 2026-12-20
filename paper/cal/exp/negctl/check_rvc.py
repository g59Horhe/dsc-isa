#!/usr/bin/env python3
"""Relaxed hwloop check: aligned setup/start/end, end on an instruction boundary,
>=3 instr, no branches, and the LAST TWO body instructions 32-bit at end-8 and end-4."""
import re,subprocess,sys
lines=subprocess.run(["riscv32-unknown-elf-objdump","-d",sys.argv[1]],capture_output=True,text=True).stdout.splitlines()
ins=[]
for l in lines:
    m=re.match(r"\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)(.*)",l)
    if m: ins.append((int(m[1],16),m[2],m[3]))
ok=True
for pc,h,mn in ins:
    if len(h)!=8: continue
    w=int(h,16)
    if w&0x7f!=0x2b or (w>>12)&7!=4 or ((w>>8)&0xf) not in (6,7): continue
    s,e=pc+4,pc+((w>>20)<<2); body=[x for x in ins if s<=x[0]<e]; p=[]
    if pc%4 or s%4 or e%4: p.append("alignment")
    if not any(x[0]==e for x in ins): p.append("end not a boundary")
    if len(body)<3: p.append("short")
    if any(x[2].startswith(("b","j","c.b","c.j")) for x in body): p.append("branch")
    if [(x[0],len(x[1])) for x in body[-2:]]!=[(e-8,8),(e-4,8)]: p.append("last two not 32-bit at end-8/end-4")
    print(f"{sys.argv[1].split('/')[-1]}: start {s:#x} end {e:#x} instr {len(body)} rvc {sum(len(x[1])==4 for x in body)}", "; ".join(p) or "ok")
    ok&=not p
sys.exit(0 if ok else 1)
