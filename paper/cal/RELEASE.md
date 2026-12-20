Research artifact for **Compressed Hardware-Loop Bodies: One ISA Rule Decides Whether Zero-Overhead Loops Pay Off Behind Slow Instruction Memory**.

[CAL code, data and reproduction instructions](https://github.com/g59Horhe/dsc-isa/tree/v1.0-cal-submission/paper/cal)

Includes 120 kernel measurements (80 shared TC baselines and 40 selective-compression runs), 9,828 five-core PC traces, formal harnesses, solver logs, 14 waveforms, and simulation summaries. The record distinguishes completed proofs, witnesses and unresolved tasks. Mixed-width loops remain outside the CV32E40P specification.

Run `bash paper/cal/verify.sh` in the extracted release to check the saved results. Use a Git clone for full replay with pinned RTL dependencies. The original TC release remains at `v1.3-tc-submission`.
