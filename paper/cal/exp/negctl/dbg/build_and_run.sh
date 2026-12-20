#!/bin/bash
# Debug copy of harness/sim_main.cpp: records the issue sequence (id_valid & is_decoding, pc_id)
# and prints (1) the first loop exit with hardware-loop count 0 still non-zero, (2) the issues
# before the first trap to address 0 (the harness sets mtvec to 0), (3) the state at the time-out.
# Built with --public-flat-rw; the measured harness itself is unchanged.
set -e; cd "$(dirname "$0")"
C=../../../../../third_party/cv32e40p
SRCS="$C/rtl/include/cv32e40p_pkg.sv $C/rtl/include/cv32e40p_apu_core_pkg.sv $C/rtl/include/cv32e40p_fpu_pkg.sv $(ls $C/rtl/*.sv | grep -v -E 'fp_wrapper|cv32e40p_top.sv' | sort) $C/bhv/cv32e40p_sim_clock_gate.sv"
[ -x obj/Vcv32e40p_core ] || verilator --cc --exe --build -j 8 -Wno-fatal -Wno-BLKANDNBLK --public-flat-rw --top-module cv32e40p_core \
  -I$C/rtl/include -I$C/rtl --Mdir obj -GCOREV_PULP=1 public.vlt $SRCS sim_main_debug.cpp > build.log 2>&1
for n in 1 2 3; do echo "== NEG_END=$n"; ./obj/Vcv32e40p_core --hex ../build/neg$n.hex --cycles 100000 --wait 0 --iwait 0 | grep -A9 "first exit" | head -10; done
