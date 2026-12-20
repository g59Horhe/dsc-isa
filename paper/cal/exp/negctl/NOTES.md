# Compressed instructions inside a CV32E40P hardware-loop body (2026-12-16)
Scalar 3x3 kernel, clip on, data port zero-wait; cycles at IWAIT 0 / 1 / 2 / 3.
8x16x16  RV32IMC ctrl         43025 69866 104799 139732
8x16x16  Xpulp ctrl (repo)    41586 79740 119610 159480
8x16x16  Xpulp, RVC body      41586 68988 103482 137976   (69 instr, 24 c.add, 57 words vs 69)
32x8x8   RV32IMC ctrl         30690 51265  76897 102529
32x8x8   Xpulp ctrl (repo)    30306 59458  89187 118916
32x8x8   Xpulp, RVC body      30306 50242  75363 100484
Checksums equal in all. RTL reason (cv32e40p_controller.sv:1290-1299): the loop-back jump fires
when pc_id + 8 == lpend, and the last-iteration decrement when pc_id + 4 == lpend, so only the
last two body instructions must be 32-bit at lpend-8 and lpend-4.
Negative controls (8x16x16): compressed at lpend-8 -> TIMEOUT; nothing at lpend-8 -> TIMEOUT;
two c.mv earlier with 32-bit last two -> correct checksum (43378 / 71676).
Spec (corev_hw_loop.rst:77) still calls this undefined; not tested with interrupts, debug or exceptions.
Files in this directory: dwconv_asm.c, run_negctl.sh, check_rvc.py, results.txt and build/.

Diagnosis of the two TIMEOUTs (2026-12-16, dbg/build_and_run.sh, debug copy of the harness):
in both, the first pass through the loop already leaves it with 3 iterations left (the core
issues lpend 0x2dc / 0x2e0 with hwlp count 3): no loop-back jump is requested, because no
instruction sits at lpend-8 with pc_id+8 == lpend. The kernel then continues with wrong state,
runs past the end of its code into non-instructions and traps forever to mtvec 0 (the harness
sets mtvec to 0), so minstret stops and the run times out. The control (NEG_END=3) never
leaves the loop early. Same failure as the formal counterexamples (early exit after one pass).
