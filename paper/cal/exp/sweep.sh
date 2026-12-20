#!/bin/bash
# Instruction-port latency sweep for the CAL letter: RV32IMC loop control, Xpulp as specified,
# and Xpulp with compressed hardware-loop bodies (rvcbody.py). Data port zero-wait, clip on.
# Same kernels and shapes as reproduce.sh's S_IF / S_IF_PW (results/ifetch_latency_sweep.txt).
# Output: results.csv (variant,kernel,shape,iwait,cycles,checksum)
set -u
cd "$(dirname "$0")"
R=../../..
SIM=$R/harness/obj_pulp/Vcv32e40p_core
GCC=riscv32-unknown-elf-gcc
CL="-DREQUANT_CLIP=1"; XP="-DXPULP_CTRL=1"
mkdir -p build
echo "variant,kernel,shape,iwait,cycles,checksum,loop_words_before,loop_words_after,compressed" > results.csv
KERNELS="scalar:sw/dwconv_asm.c unal:sw/dwconv_simd_asm.c al:sw/dwconv_simd_al_asm.c pair:sw/dwconv_simd_pair_asm.c pw:sw/pwconv_asm.c pws:sw/pwconv_simd_asm.c"
for kv in $KERNELS; do
  k=${kv%%:*}; src=${kv#*:}
  case $k in pw|pws) SHAPES="16:16:8:8";; *) SHAPES="8:16:16 32:8:8";; esac
  for shape in $SHAPES; do
    IFS=: read -r f1 f2 f3 f4 <<< "$shape"
    if [ -n "$f4" ]; then D="-DCI=$f1 -DCO=$f2 -DH=$f3 -DW=$f4"; sn="${f1}x${f2}x${f3}x${f4}"; else D="-DCH=$f1 -DH=$f2 -DW=$f3"; sn="${f1}x${f2}x${f3}"; fi
    for var in rv xp xprvc; do
      p=build/${k}_${sn}_${var}; info=",,"
      case $var in
        rv) $GCC -I$R/sw -march=rv32imc -mabi=ilp32 -nostdlib -nostartfiles -O2 $CL $D -T $R/sw/link.ld $R/sw/crt0.S $R/$src -o $p.elf 2>/dev/null ;;
        xp) $GCC -I$R/sw -march=rv32imc -mabi=ilp32 -nostdlib -nostartfiles -O2 $XP $CL $D -T $R/sw/link.ld $R/sw/crt0.S $R/$src -o $p.elf 2>/dev/null ;;
        xprvc) out=$(python3 rvcbody.py $p $src "-O2 $XP $CL $D" 2>&1 | grep '^loop') || { echo "FAIL $p: $out" >&2; continue; }
               echo "$out" | sed "s/^/$k $sn: /" >&2
               info=$(echo "$out" | awk '{c+=$6; a+=$8; b+=substr($11,1,length($11)-1)} END {print b "," a "," c}') ;;
      esac
      if [ $var != xprvc ]; then riscv32-unknown-elf-objcopy -O binary $p.elf $p.bin; python3 $R/sw/bin2hex.py $p.bin > $p.hex; fi
      for iw in 0 1 2 3; do
        r=$($SIM --hex $p.hex --cycles 50000000 --wait 0 --iwait $iw 2>/dev/null)
        c=$(echo "$r" | grep -oP 'MEASURED \K[0-9]+'); chk=$(echo "$r" | grep -oP 'value = \K[0-9]+')
        echo "$var,$k,$sn,$iw,${c:-TIMEOUT},${chk:-none},$info" >> results.csv
      done
    done
  done
done
