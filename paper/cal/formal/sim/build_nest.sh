#!/bin/bash
# build_nest.sh NA NB NC RELAX IRQ DBG KW -> objn_.../Vfv_nest  (both loop counts 1..4)
set -e
cd "$(dirname "$0")"
A=$1; B=$2; C=$3; R=$4; I=$5; D=$6; K=$7; o=objn_${A}_${B}_${C}_${R}_${I}${D}_${K}; NS=$((A+B+C))
verilator --cc --exe --build -O2 -Wno-fatal -Wno-lint -Wno-style -Wno-BLKANDNBLK -Wno-UNOPTFLAT --top-module fv_nest \
  -GNA=$A -GNB=$B -GNC=$C -GRELAX=$R -GC0MAX=4 -GC1MAX=4 -GIRQ=$I -GDBG=$D -GKW=$K \
  -CFLAGS "-O2 -DNEST -DNN=$NS -DRELAXV=$R -DIRQV=$I -DDBGV=$D -DKWV=$K" \
  --Mdir $o ../cv32e40p_fv.v ../fv_nest.sv simtop.cpp -j 4 > $o.log 2>&1 || { grep -E "%Error" $o.log | head; exit 1; }
echo $o/Vfv_nest
