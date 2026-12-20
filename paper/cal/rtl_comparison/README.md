# Which RISC-V hardware loops depend on the last two instruction widths?

The two-instruction rule follows from how this version of CV32E40P schedules its redirect and decrement. X-HEEP's CV32E40PX shares the same logic. Two other PULP designs use the last instruction's address directly, and BRV32P uses an explicit loop-end instruction. The experiment tests control flow in pinned RTL. It neither changes an ISA contract nor extends the formal proof to another core.

## A minimal comparison

W denotes a 32-bit instruction and C a 16-bit instruction. All loops below start at byte 8 and end just before byte 20. For three iterations and the fastest memory setting, changing CCWW to CWCW moves a compressed instruction to the penultimate position while preserving byte length, instruction count and the address of the final instruction. BRV32P's last W is its mandatory explicit loop-end marker.

| Layout | Body PCs per iteration | CV32E40P and CV32E40PX | RI5CY, Flex-V and BRV32P |
|---|---|---|---|
| CCWW | 8, 10, 12, 16 | Three passes | Three passes |
| CWCW | 8, 10, 14, 16 | One pass | Three passes |

At CWCW, the 32-bit instruction at 10 straddles the word boundary at 12. No instruction starts at 12, so the decode PC cannot equal the exclusive end minus eight. The final instruction still starts at 16. Neither final-PC detection nor an explicit marker needs a decode event at 12.

## Pinned RTL and counts

The numerator counts traces matching the expected PC sequence through first issue or retirement of the exit. The denominator counts experiments. The table uses **only bodies whose byte length is a multiple of four and counts 2 and 3**. Each column identifies the widths of the last two instructions. A dash means the ISA mechanism needs a 32-bit final marker. Pairs of related cores share substantial RTL.

| Core | WW | CW | WC | CC |
|---|---:|---:|---:|---:|
| [CV32E40P](https://github.com/openhwfoundation/cv32e40p/blob/b353438ff469c030c89f6804f3b24a2852880e8b/rtl/cv32e40p_controller.sv#L1290-L1304) | 252/252 | 0/252 | 0/252 | 0/252 |
| [CV32E40PX](https://github.com/x-heep/cv32e40px/blob/1f75b23d2388c861cfc9660aee8a9961ea25134f/rtl/cv32e40px_controller.sv#L1307-L1321) | 252/252 | 0/252 | 0/252 | 0/252 |
| [RI5CY, pulpissimo-v3.4.0](https://github.com/openhwfoundation/cv32e40p/blob/be1fdf506facb6468a41ed325dcbfaa88a4e0c51/rtl/riscv_hwloop_controller.sv#L56-L96) | 252/252 | 252/252 | 252/252 | 252/252 |
| [Flex-V](https://github.com/pulp-platform/flex-v/blob/e9355c2f6ec4c105abdff39489e5d1be93bc4374/rtl/riscv_hwloop_controller.sv#L56-L96) | 252/252 | 252/252 | 252/252 | 252/252 |
| [BRV32P](https://github.com/BrendanJamesLynskey/BRV32P_RISCV_Core/blob/942cd87f0a89b44a071b648a2fdf1ff2ca69bf5c/rtl/core/loop_unit.v#L46-L69) | 126/126 | 126/126 | — | — |

WW includes 24 uncompressed controls per CV core and 228 runs with at least one compressed instruction. The 252 trials in a CV cell are 63 distinct layouts across six body lengths, two trip counts and two grant schedules. Count 1 never takes a back edge and is reported separately by the checker. Every count-1 trace passed. Additional trials with body size equal to 2 modulo 4 passed on RI5CY, Flex-V and BRV32P. The CV implementations require word-aligned endpoints, so those trials were omitted for them.

* **CP and PX.** Each uses an exclusive end, fixed decode-PC offsets and word-aligned loop registers. See [PX redirect and decrement](https://github.com/x-heep/cv32e40px/blob/1f75b23d2388c861cfc9660aee8a9961ea25134f/rtl/cv32e40px_controller.sv#L841-L860) and [address storage](https://github.com/x-heep/cv32e40px/blob/1f75b23d2388c861cfc9660aee8a9961ea25134f/rtl/cv32e40px_hwloop_regs.sv#L69-L84). Both [the CV32E40P manual](https://docs.openhwfoundation.org/projects/cv32e40p-user-manual/en/latest/corev_hw_loop.html) and [PX documentation](https://github.com/x-heep/cv32e40px/blob/1f75b23d2388c861cfc9660aee8a9961ea25134f/docs/source/corev_hw_loop.rst#L52-L79) forbid RVC inside loop bodies. Failures outside those constraints are experimental observations.
* **RI and FLEX.** The controllers are byte-identical at these revisions. The [RI5CY fetch address](https://github.com/openhwfoundation/cv32e40p/blob/be1fdf506facb6468a41ed325dcbfaa88a4e0c51/rtl/riscv_if_stage.sv#L307-L319) and [Flex-V fetch address](https://github.com/pulp-platform/flex-v/blob/e9355c2f6ec4c105abdff39489e5d1be93bc4374/rtl/riscv_if_stage.sv#L331-L343) are compared with an inclusive final-instruction PC. A match with trips remaining generates the redirect and a decrement indication, accounting for a decrement in flight. The register update is gated in decode. See also the [unaligned compressed path](https://github.com/pulp-platform/flex-v/blob/e9355c2f6ec4c105abdff39489e5d1be93bc4374/rtl/riscv_prefetch_buffer.sv#L131-L188).
* **BRV.** Xbrvdsp marks the end using lp.end or a marked MAC. The [core redirects in EX](https://github.com/BrendanJamesLynskey/BRV32P_RISCV_Core/blob/942cd87f0a89b44a071b648a2fdf1ff2ca69bf5c/rtl/core/brv32p_core.v#L617-L657). The test uses lp.end. The instruction mix differs, so no speed comparison is intended.
* **Separate RTL-only check.** [Snitch FREP](https://github.com/pulp-platform/snitch_cluster/blob/8142c0f2da6b08dd60f2169d15fb4079a9f44a76/hw/snitch_fp_ss/src/snitch_sequencer.sv#L335-L355) counts buffered instruction slots in a floating-point sequencer. This tests a different architectural question and is excluded from the simulation matrix.

## Method and limits

Verilator 5.020, default two-state initialization, synthesis defines, no ISA constraint assertions. One loop starts at byte 8 after count initialization and setup. All eligible width layouts for 3–8 instructions and trip counts 1–3 were enumerated. The same increment of x6 is encoded as addi or c.addi, except for the BRV marker. Exit is a self-jump. Each trace must include the two setup PCs, each body PC in order the requested number of times and the exit PC. The driver stops on reaching exit, exceeding the expected length or hitting the 250-cycle guard. The first four cores use id_valid and is_decoding. BRV uses retire_valid.

The two grant schedules accept every request or accept requests on even cycles only, with responses one cycle after a grant. BRV has an always-ready synchronous instruction memory. RI and FLEX use the 32-bit fetch path, a test-enabled clock gate and the PX vendored fpnew type package with floating point disabled. Legacy Verilator warnings are nonfatal. These checks do not establish register-state correctness, behavior for different instruction mixes, arbitrary stalls, interrupts, debug, nesting, performance or ISA support. One mixed layout that works disproves a universal need for two wide final instructions. A finite sweep cannot prove sufficiency across programs.

## Reproduce

Run `python3 check.py` here for an offline recheck of all 9,828 saved traces. The Python reference recomputes all address sequences and checks matrix completeness, the observed pass pattern and equality within each pair of related cores. The CSV field `aligned` refers to total body size being divisible by four. `ok` indicates PC agreement, including for experimental layouts that deliberately violate the rule.

Run `bash replay.sh` for a fresh build in a temporary directory. Requires GNU tar, Git history for both CV32E40P revisions in the existing submodule, curl, Python 3, Verilator, make and a C++ compiler. The optional first argument selects a different CV32E40P checkout. The script downloads the remaining three pinned sources and checks the archive commit IDs. For offline use, set `RTL_ARCHIVES` to an absolute directory with GitHub tarballs PX.tgz, FLEX.tgz and BRV.tgz. Budget about 1 GB of scratch disk. Replay outputs stay in the printed temporary directory. No proof jobs or paper builds are launched.
