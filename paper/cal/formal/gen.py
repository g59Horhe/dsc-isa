#!/usr/bin/env python3
"""Write one SymbiYosys file per formal task.
usage: gen.py NAME MODE DEPTH ENGINE "chparam args" [TOP]   (TOP: fv_top or fv_nest)"""
import sys
name, mode, depth, engine, params = sys.argv[1:6]
top = sys.argv[6] if len(sys.argv) > 6 else "fv_top"
open(f"{name}.sby", "w").write(f"""[options]
mode {mode}
depth {depth}
multiclock off

[engines]
{engine}

[script]
read -formal cv32e40p_fv.v
read -formal {top}.sv
chparam {params} {top}
prep -flatten -top {top}
async2sync
opt -full
techmap
opt -fast
memory_map -formal
simplemap
setundef -anyseq
opt_clean

[files]
cv32e40p_fv.v
{top}.sv
""")
