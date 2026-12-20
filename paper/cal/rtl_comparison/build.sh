#!/bin/bash
set -eu
shopt -s nullglob
case "$1" in
  CP|PX)
  prefix=cv32e40p; test "$1" = CP || prefix=cv32e40px
  d=$2/rtl; files=(-DCV -I$d/include $d/include/*.sv "$2/bhv/${prefix}_sim_clock_gate.sv")
  for f in "$d"/"$prefix"_*.sv; do case "$f" in *_register_file_latch.sv|*_fp_wrapper.sv|*_top.sv) continue;; esac; files+=("$f"); done;;
  RI|FLEX)
  d=$2/rtl; files=(-I$d/include "$3"/rtl/vendor/pulp_platform_fpnew/src/fpnew_pkg.sv "$d/include/apu_core_package.sv" "$d/include/riscv_defines.sv")
  for f in "$d"/*.sv;do case "$f" in *_register_file_latch.sv|*tracer.sv) continue;; esac; files+=("$f"); done;;
  BRV) files=(-I$2/rtl/pkg "$2"/rtl/core/*.v "$2"/rtl/periph/zkr_*.v);;
  *) exit 2;;
esac
verilator --cc --exe -Wno-fatal -Wno-BLKANDNBLK -Wno-PINMISSING -DSYNTHESIS -D"$1" --top-module probe --Mdir "obj_$1" "${files[@]}" probe.sv probe.cpp
make -C "obj_$1" -j2 -f Vprobe.mk
