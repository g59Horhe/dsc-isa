# Formal check of the relaxed hardware-loop rule

Claim under test (letter, Section 2): CV32E40P's hardware loops work with compressed
(RVC) instructions in the body as long as the **last two body instructions are 32-bit and
the body is a whole number of words**. The manual's rule (no RVC anywhere in the body) is
the special case with no compressed instruction.

Everything here runs on a copy of the synthesised RTL (`../../../syn/build/cv32e40p.v`,
the same revision as the measurements). The generated RTL is rebuilt from the pinned submodule.

## Files

| File | What it is |
|---|---|
| `prep.py` | Makes `cv32e40p_fv.v` from the sv2v output: the latch clock gate becomes a wire; two observation ports are added (`fv_pc_id` = `pc_id`, `fv_issue` = `id_valid & is_decoding`, the tracer's issue condition). |
| `fv_top.sv` | Single-loop testbench: symbolic program (body layout, instruction kinds, loop count), OBI instruction and data ports with arbitrary timing, optional interrupt and debug requests, and the checker. Header comment gives the details. |
| `fv_nest.sv` | Nested-loop testbench (outer prefix, inner loop, outer tail); same ports and checker style. |
| `matrix.py` | The formal matrix: every task, its parameters and its expected result. |
| `run_formal.py` | Runs the matrix in `runs/` and writes `results.txt`; exits 1 on any unexpected status. |
| `gen.py` | Writes one `.sby` file (used by `run_formal.py`). |
| `trace.py` | Prints the issue sequence of a counterexample (`trace.py runs/NAME/engine_0/trace.vcd`). |
| `sim/` | Verilator random-timing simulation of the same testbenches (`run_sim.sh` → `sim/results.txt`). |
| `mkformal.py` | Writes `../gen/formal.tex` (numbers for the letter) from `results.txt` and `sim/results.txt`. |

## What is checked

The checker follows every instruction that leaves decode. Outside the interrupt and debug
handlers, the issue addresses must be exactly the prologue, then the body `CNT` times, then
the loop exit. An interrupt or debug entry is taken from decode without issuing that
instruction and the handler (`mret`/`dret`) returns to it, so the expected sequence is the
same with them. Two more assertions: neither port model ever has more than 4 requests
outstanding, and (`gap_n4`) with every memory delay bounded to `WMAX` cycles, an
instruction issues at least every `GAP` cycles until the exit, so the program terminates.

Symbolic: body layout (which slots are 16-bit), the kind of every slot (32-bit:
`addi`, `mulh`, `cv.lw` post-increment, `lw`; 16-bit: `c.addi`, `c.mv`, `c.lw`, `c.add`),
the loop count(s), and in every cycle the grant and response of both ports, the interrupt
line and the debug request.

Proofs are unbounded (rIC3 in `prove` mode, no depth limit). Negative controls break the rule
and must fail; cover tasks show that complete runs (with a handler entered from inside the
body, where enabled) exist, so the proofs are not vacuous.

## What is not covered

- Bodies longer than the slot counts in `matrix.py`, other instruction kinds, counts above
  the `CMAX` values; the simulation matrix goes further (up to 8 slots, counts up to 4) but is
  not a proof.
- Exceptions raised inside the body (illegal instruction, `ecall`, `ebreak`, bus errors),
  branches and jumps in the body (forbidden by the manual anyway), `cv.start`/`cv.end`/`cv.count`
  forms, loops set up with `cv.setupi`.
- Only the issue sequence is checked. Register equivalence is outside the proof.
- The clock gate is replaced by a wire (the programs never sleep).

## Scope and replay

The saved PASS rows cover single-loop issue order for 3–5 slots and counts 1–3
without interrupts or debug. Progress is checked separately for four slots
with at most two delay cycles per port operation. The fixed program has a
separate rIC3 result. The independent super_prove attempt returned UNKNOWN.
Six slots, combined interrupts and debug, and nested proofs timed out.
The four follow-ups have no completed verdict. A missing row or NONE means
no result. Expected FAIL on a witness or negative control is intentional.
Witnesses assume the expected sequence and show reachability only.

Use a disposable checkout for new runs since the drivers overwrite results.
From the repository root with sv2v 0.0.13, run

```bash
make -C syn convert SV2V="$(command -v sv2v)"
cd paper/cal/formal
python3 prep.py
sha256sum -c model.sha256
```

For a single optional proof use `python3 run_formal.py 1 spec_n3`.
The driver requires SymbiYosys, Yosys and the engine listed in matrix.py
(rIC3 1.5.2 for the positive proofs, Yices for cover). The full matrix
can take many hours and returns nonzero for unresolved tasks. For Verilator
simulation alone run `bash sim/run_sim.sh` after model preparation.
The archived waveforms and solver logs in evidence/ are independent of runs/.
For example, inspect the interrupt witness with

```bash
gzip -dc evidence/wit_irq_sl_n4.vcd.gz | python3 trace.py /dev/stdin
```
