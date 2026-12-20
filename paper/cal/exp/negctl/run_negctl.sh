#!/bin/bash
# Negative controls for the relaxed rule (8x16x16, scalar Xpulp kernel with compressed body).
# dwconv_asm.c here = sw/dwconv_asm.c + dwconv_asm.patch (RVC_BODY, HWL_WORDS, NEG_END).
# NEG_END 1: compressed at lpend-8; 2: no instruction starts at lpend-8; 3: control, last two 32-bit.
set -u; cd "$(dirname "$0")"; R=../../../..; mkdir -p build
SIM=$R/harness/obj_pulp/Vcv32e40p_core
for v in "0 58" "1 60" "2 61" "3 61"; do set -- $v
  riscv32-unknown-elf-gcc -I. -I$R/sw -march=rv32imc -mabi=ilp32 -nostdlib -nostartfiles -O2 -DXPULP_CTRL=1 -DREQUANT_CLIP=1 -DRVC_BODY=1 -DNEG_END=$1 -DHWL_WORDS=$2 -DCH=8 -DH=16 -DW=16 -T $R/sw/link.ld $R/sw/crt0.S dwconv_asm.c -o build/neg$1.elf 2>/dev/null
  riscv32-unknown-elf-objcopy -O binary build/neg$1.elf build/neg$1.bin; python3 $R/sw/bin2hex.py build/neg$1.bin > build/neg$1.hex
  r=$($SIM --hex build/neg$1.hex --cycles 2000000 --wait 0 --iwait 0 2>&1)
  echo "NEG_END=$1: $(python3 check_rvc.py build/neg$1.elf | sed 's/^[^:]*: //') | $(echo "$r" | grep -oE 'MEASURED [0-9]+|value = [0-9]+|TIMEOUT.*' | tr '\n' ' ')"
done
