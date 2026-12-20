#!/usr/bin/env python3
"""Formal matrix for the relaxed hardware-loop rule. Each entry: name, testbench, chparam
settings, sby mode, engine, expected status. run_formal.py runs them and checks the result.
All proofs are unbounded (rIC3 prove: no depth limit) over every layout, instruction kind
and loop count the parameters allow, and every grant/response timing on both ports."""
K = "-set KW 2"
ENG = "aiger rIC3"
COV = "smtbmc yices"
M = [
    # name             top       params                                                     mode     engine expect
    ("spec_n3",       "fv_top",  f"-set N 3 -set CMAX 3 -set RELAX 1 {K}",                  "prove", ENG, "PASS"),
    ("rel_n4",        "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 {K}",                  "prove", ENG, "PASS"),
    ("rel_n5",        "fv_top",  f"-set N 5 -set CMAX 3 -set RELAX 1 {K}",                  "prove", ENG, "PASS"),
    ("rel_n6",        "fv_top",  f"-set N 6 -set CMAX 3 -set RELAX 1 {K}",                  "prove", ENG, "PASS"),
    ("irq_n4",        "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 {K}", "prove", ENG, "PASS"),
    ("irq_n5",        "fv_top",  f"-set N 5 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 {K}", "prove", ENG, "PASS"),
    ("nest",          "fv_nest", f"-set NA 1 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 {K}", "prove", ENG, "PASS"),
    ("nest_irq",      "fv_nest", f"-set NA 1 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 -set IRQ 1 -set DBG 1 {K}", "prove", ENG, "PASS"),
    ("gap_n4",        "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set WMAX 2 -set GAP 16 {K}", "prove", ENG, "PASS"),
    # smaller follow-ups (added after irq_n4, irq_n5 and nest hit the 3 h cap): interrupt and debug
    # proved apart, counts up to 2 (2 still covers a handler entry before the jump back), longer cap
    ("irqonly_n4",    "fv_top",  f"-set N 4 -set CMAX 2 -set RELAX 1 -set IRQ 1 {K}",       "prove", ENG, "PASS"),
    ("dbgonly_n4",    "fv_top",  f"-set N 4 -set CMAX 2 -set RELAX 1 -set DBG 1 {K}",       "prove", ENG, "PASS"),
    ("nest_small",    "fv_nest", f"-set NA 0 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 {K}", "prove", ENG, "PASS"),
    # cross-check with an independent engine on one fixed program: c.lw, c.add, cv.lw, mulh; count 2
    ("xcheck_ric3",   "fv_top",  f"-set N 4 -set FIXED 1 -set SZV 12 -set KINDV 110 -set CNTV 2 -set RELAX 1 {K}", "prove", ENG, "PASS"),
    ("xcheck_suprove","fv_top",  f"-set N 4 -set FIXED 1 -set SZV 12 -set KINDV 110 -set CNTV 2 -set RELAX 1 {K}", "prove", "aiger suprove", "PASS"),
    # super_prove returned UNKNOWN on this program after 71 min; ABC's PDR as the independent engine instead
    ("xcheck_pdr",    "fv_top",  f"-set N 4 -set FIXED 1 -set SZV 12 -set KINDV 110 -set CNTV 2 -set RELAX 1 {K}", "prove", "abc pdr", "PASS"),
    # negative controls: the same checks with the rule broken must fail
    ("neg_n3",        "fv_top",  f"-set N 3 -set CMAX 3 -set RELAX 0 {K}",                  "prove", ENG, "FAIL"),
    ("neg_n4",        "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 0 {K}",                  "prove", ENG, "FAIL"),
    ("neg_irq_n4",    "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 0 -set IRQ 1 -set DBG 1 {K}", "prove", ENG, "FAIL"),
    ("neg_nest_inner","fv_nest", f"-set NA 1 -set NB 4 -set NC 3 -set C0MAX 2 -set C1MAX 2 -set RELAX 2 {K}", "prove", ENG, "FAIL"),
    ("neg_nest_tail", "fv_nest", f"-set NA 1 -set NB 4 -set NC 3 -set C0MAX 2 -set C1MAX 2 -set RELAX 3 {K}", "prove", ENG, "FAIL"),
    # non-vacuity: complete runs exist
    ("cov_rel_n4",    "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 {K}",                  "cover", COV, "PASS"),
    # witnesses (WIT>0: the checker is assumed, the goal asserted unreachable, so the expected
    # counterexample is a correct complete run that reaches the goal)
    ("wit_irq_n4",    "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 2 {K}", "prove", ENG, "FAIL"),
    ("wit_dbg_n4",    "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 3 {K}", "prove", ENG, "FAIL"),
    ("wit_irq_sl_n4", "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 4 {K}", "prove", ENG, "FAIL"),
    ("wit_dbg_l_n4",  "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 5 {K}", "prove", ENG, "FAIL"),
    ("wit_nest",      "fv_nest", f"-set NA 1 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 -set WIT 1 {K}", "prove", ENG, "FAIL"),
    ("wit_nest_irq",  "fv_nest", f"-set NA 1 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 2 {K}", "prove", ENG, "FAIL"),
    ("wit_nest_dbg",  "fv_nest", f"-set NA 1 -set NB 4 -set NC 2 -set C0MAX 2 -set C1MAX 2 -set RELAX 1 -set IRQ 1 -set DBG 1 -set WIT 3 {K}", "prove", ENG, "FAIL"),
    ("cov_gap_n4",    "fv_top",  f"-set N 4 -set CMAX 3 -set RELAX 1 -set WMAX 2 -set GAP 16 {K}", "cover", COV, "PASS"),
]
# time caps in seconds for proofs expected to pass (default 3 h)
CAP = {"xcheck_pdr": 4 * 3600, "irqonly_n4": 6 * 3600, "dbgonly_n4": 6 * 3600, "nest_small": 5 * 3600}
