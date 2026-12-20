#!/bin/bash
# build.sh N RELAX CMAX IRQ DBG KW -> obj_N_RELAX_C_IRQDBG_KW/Vfv_top
set -e
cd "$(dirname "$0")"
N=$1; R=$2; C=$3; I=$4; D=$5; K=$6; o=obj_${N}_${R}_${C}_${I}${D}_${K}
verilator --cc --exe --build -O2 -Wno-fatal -Wno-lint -Wno-style -Wno-BLKANDNBLK -Wno-UNOPTFLAT --top-module fv_top \
  -GN=$N -GRELAX=$R -GCMAX=$C -GIRQ=$I -GDBG=$D -GKW=$K -CFLAGS "-O2 -DNN=$N -DRELAXV=$R -DIRQV=$I -DDBGV=$D -DKWV=$K" \
  --Mdir $o ../cv32e40p_fv.v ../fv_top.sv simtop.cpp -j 4 > $o.log 2>&1 || { grep -E "%Error" $o.log | head; exit 1; }
echo $o/Vfv_top
