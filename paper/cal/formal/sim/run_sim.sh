#!/bin/bash
# Random-timing simulation matrix for the relaxed rule (see simtop.cpp). Writes results.txt.
# Relaxed configurations must have 0 failing runs; negative controls (RELAX=0, 2, 3) must fail.
set -u
cd "$(dirname "$0")"
SEEDS=${SEEDS:-20}; LIMIT=50000
out=results.txt; : > $out.tmp
run() {  # expect binary seeds
  local exp=$1 b=$2 s=$3 line
  line=$($b $s $LIMIT | tail -1)
  case "$exp:$line" in
    pass:*" 0 failing"*) v=ok ;; fail:*" 0 failing"*) v=UNEXPECTED ;; fail:*) v=ok ;; *) v=UNEXPECTED ;;
  esac
  echo "$v expect-$exp | $line" >> $out.tmp
}
jobs_wait() { while [ $(jobs -r | wc -l) -ge ${PAR:-12} ]; do sleep 1; done; }
# single loop, relaxed: N = 4..8 slots, four kinds, counts 1..4; with and without interrupts and debug
for n in 4 5 6 7 8; do for id in "0 0" "1 1"; do
  b=$(./build.sh $n 1 4 $id 2) || exit 1; jobs_wait; run pass $b $SEEDS &
done; done
# single loop, rule broken
for n in 3 4 5 6; do b=$(./build.sh $n 0 4 1 1 2) || exit 1; jobs_wait; run fail $b 3 & done
# nested loops: outer prefix, inner body, outer tail; relaxed, then inner rule or tail rule broken
for cfg in "1 4 2" "2 4 4" "0 5 4"; do for id in "0 0" "1 1"; do
  b=$(./build_nest.sh $cfg 1 $id 2) || exit 1; jobs_wait; run pass $b 5 &
done; done
for cfg in "1 4 3"; do for r in 2 3; do b=$(./build_nest.sh $cfg $r 1 1 2) || exit 1; jobs_wait; run fail $b 2 & done; done
wait
sort -t'|' -k2 $out.tmp > $out; rm $out.tmp
cat $out
grep -q UNEXPECTED $out && { echo "SIMULATION MATRIX: UNEXPECTED RESULT"; exit 1; }
echo "SIMULATION MATRIX: all as expected"
