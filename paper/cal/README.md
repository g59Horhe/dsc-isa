# Compressed hardware-loop bodies

This directory contains the CAL experiments. The repository at this tag includes
the baseline software and simulator from v1.3-tc-submission. The change is
experimental. The CV32E40P manual still forbids compressed instructions in these loops.

## Check the saved results

Run from the repository root on Linux with Bash, Python 3, gzip, diffutils and GNU coreutils.

```bash
bash paper/cal/verify.sh
```

This checks the manifest and waveforms, rebuilds the saved-result tables in a
temporary directory and validates each recorded PC sequence against its expected
behavior. Messages about unresolved proofs and excluded tasks are expected.
The script starts no simulators or solvers.

| Location | Contents |
|---|---|
| exp/results.csv | Ten kernel–shape pairs × four instruction wait settings × three variants. rv and xp reproduce the 80 TC baselines. xprvc supplies 40 new measurements. |
| exp/build | Measured binary and hex images, original and rewritten assembly. Host paths in assembly comments are relative to the repository. |
| exp/negctl | Two deliberately invalid endings and two controls, with the debug harness and observed outputs. |
| rtl_comparison | Five pinned core revisions, driver, expected-address checker and 9,828 CSV traces. See [replay instructions](rtl_comparison/README.md). |
| formal | Symbolic testbenches, proof matrix, results, attempt logs and waveforms. See [proof scope](formal/README.md). Local paths in logs have been shortened. |
| formal/sim | Simulation driver and aggregate results for 9,228,288 rule-respecting runs plus negative controls. Individual simulation histories were not archived. |
| gen | Numerical extracts and tables used in the letter. |

## Replay measurements

Use a fresh clone with Git history for both tags. These commands overwrite
generated measurement files in that clone. Tools used for the kernel sweep
were Verilator 5.020 and riscv32-unknown-elf GCC 16.1.0 with matching binutils.
Install GNU Make, a C++ compiler, Python 3 and GNU grep with PCRE support.

```bash
git clone --branch v1.0-cal-submission https://github.com/g59Horhe/dsc-isa.git cal-replay
cd cal-replay
git submodule update --init third_party/cv32e40p
make -C harness pulp
cd paper/cal
bash exp/sweep.sh
python3 -B exp/audit.py
python3 -B exp/mktable.py
git diff --exit-code -- exp/results.csv gen/
bash exp/negctl/run_negctl.sh
```

The audit checks the baseline against the TC tag, compares 375 instruction
pairs and repeats three fetch measurements. NEG_END 1 and 2 should time out.
For the debug trace run `bash exp/negctl/dbg/build_and_run.sh` after the controls.
The cross-core replay and formal model preparation have separate instructions
above. Upstream RTL is obtained from pinned sources. GitHub source archives
omit submodule contents. The checksums describe the distributed snapshot,
before any replay regenerates assembly comments with machine-specific paths.
