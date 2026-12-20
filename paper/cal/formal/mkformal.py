#!/usr/bin/env python3
"""Numbers for the letter's formal-check paragraph, from results.txt (run_formal.py) and
sim/results.txt (sim/run_sim.sh). The four optional follow-ups can be absent or
stopped. Only completed PASS results can support a positive proof claim."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
fail = []

# ---- formal ----
rows = {}
for line in open(os.path.join(HERE, "results.txt")):
    if line.startswith("#") or not line.strip(): continue
    name, top, mode, exp, st, secs, steps, verdict, params = [x.strip() for x in line.split("|")]
    if name in rows: sys.exit(f"Duplicate formal row: {name}")
    rows[name] = dict(top=top, mode=mode, exp=exp, st=st, secs=int(secs), steps=steps, verdict=verdict, params=params,
                      p=dict(re.findall(r"-set (\w+) (\d+)", params)))
from matrix import M
optional = {"irqonly_n4", "dbgonly_n4", "nest_small", "xcheck_pdr"}
for name, top, params, mode, engine, exp in M:
    r = rows.get(name)
    if name in optional and (r is None or r["st"] == "NONE"):
        print(f"Unfinished follow-up excluded: {name}")
    elif r is None:
        fail.append(f"formal {name} missing")
    elif (r["top"], r["params"], r["mode"], r["exp"]) != (top, params, mode, exp):
        fail.append(f"formal {name} settings differ from matrix.py")
    elif r["st"] in ("TIMEOUT", "UNKNOWN") and mode == "prove" and exp == "PASS":
        print(f"No proof: {name} ({r['st']})")
    elif r["st"] != exp or r["verdict"] != "ok":
        fail.append(f"formal {name} {r['st']} (expected {exp})")
if rows.keys() - {m[0] for m in M}: fail.append("unknown formal tasks")
if fail: sys.exit("FAILED: " + "; ".join(fail))

proved = {n: r for n, r in rows.items() if r["mode"] == "prove" and r["exp"] == "PASS" and r["st"] == "PASS"}
for name in ("rel_n6", "irq_n4", "irq_n5", "nest", "nest_irq"):
    if rows[name]["st"] != "TIMEOUT":
        sys.exit(f"{name} changed. Review the timeout paragraph.")
if rows["xcheck_suprove"]["st"] != "UNKNOWN" or "xcheck_ric3" not in proved or optional.intersection(proved):
    sys.exit("Cross-check or follow-up changed. Review the claims in the letter.")
single = [int(r["p"]["N"]) for n, r in proved.items() if n.startswith(("rel_", "spec_"))]
if sorted(single) != [3, 4, 5] or "gap_n4" not in proved:
    sys.exit("Proof scope changed. Review the single-loop and progress claims before rebuilding.")
cmax = {r["p"]["CMAX"] for n, r in proved.items() if n.startswith(("rel_", "spec_"))}
# interrupt and debug claims: largest proved single-loop body with that request enabled, and its count bound
def hp(key):
    rs = [r["p"] for r in proved.values() if r["top"] == "fv_top" and r["p"].get(key) == "1"]
    return max(rs, key=lambda p: (int(p["N"]), int(p["CMAX"]))) if rs else None
hirq, hdbg = hp("IRQ"), hp("DBG")
# a claim whose proof timed out gets no macro: the letter then fails to build until its text is changed
nest = next((proved[n]["p"] for n in ("nest", "nest_small") if n in proved), None)
gap = proved["gap_n4"]["p"] if "gap_n4" in proved else None
for what, ok in (("nested-loop", nest), ("termination (GAP)", gap), ("interrupt", hirq), ("debug", hdbg)):
    if not ok: print(f"NO {what} PROOF: drop that claim from the letter")
neg_steps = [int(s) for n, r in rows.items() if n.startswith("neg_") for s in r["steps"].split(",") if s]
assert len(cmax) == 1
macros = {"FvSlotsMin": min(single), "FvSlotsMax": max(single), "FvCmax": cmax.pop()}
if hirq: macros.update({"FvIrqSlotsMax": hirq["N"], "FvIrqCmax": hirq["CMAX"]})
if hdbg: macros.update({"FvDbgSlotsMax": hdbg["N"], "FvDbgCmax": hdbg["CMAX"]})
if nest: macros.update({"FvNestPrefix": nest["NA"], "FvNestInner": nest["NB"], "FvNestTail": nest["NC"],
                        "FvNestCmax": max(int(nest["C0MAX"]), int(nest["C1MAX"]))})
if gap: macros.update({"FvGap": gap["GAP"], "FvWmax": gap["WMAX"], "FvGapSlots": gap["N"]})
macros.update({
    "FvNProofs": len(proved),
    "FvNNeg": sum(1 for n in rows if n.startswith("neg_")),
    "FvNWit": sum(n.startswith("wit_") for n in rows),
    "FvNCover": sum(n.startswith("cov_") for n in rows),
    "FvNegMaxStep": max(neg_steps),
    "FvLongestHours": f"{max(r['secs'] for r in proved.values()) / 3600:.1f}",
})

# ---- simulation ----
runs = progs = handlers = 0; maxslots = 0; neg_ok = 0
for line in open(os.path.join(HERE, "sim", "results.txt")):
    v, rest = line.split("|", 1)
    if not v.startswith("ok"): fail.append("sim: " + line.strip())
    m = re.search(r"(single|nest) N=(\d+) KW=\d RELAX=(\d) IRQ=(\d) DBG=(\d): (\d+) programs, (\d+) runs, (\d+) failing.*?(\d+) mret, (\d+) dret", rest)
    if not m: fail.append("sim unparsed: " + line.strip()); continue
    kind, n, relax = m.group(1), int(m.group(2)), int(m.group(3))
    if relax == 1:
        if int(m.group(8)) != 0: fail.append("sim failure: " + line.strip())
        runs += int(m.group(7)); progs += int(m.group(6)); handlers += int(m.group(9)) + int(m.group(10))
        if kind == "single": maxslots = max(maxslots, n)
    else:
        neg_ok += 1
if fail: sys.exit("FAILED: " + "; ".join(fail))
fmt = lambda x: f"{x:,}".replace(",", "{,}")
macros.update({"SimRuns": fmt(runs), "SimPrograms": fmt(progs), "SimHandlers": fmt(handlers),
               "SimSlotsMax": maxslots, "SimNNeg": neg_ok})

os.makedirs(os.path.join(HERE, "..", "gen"), exist_ok=True)
with open(os.path.join(HERE, "..", "gen", "formal.tex"), "w") as f:
    f.write("% generated by formal/mkformal.py from formal/results.txt and formal/sim/results.txt; do not edit\n")
    for k, v in macros.items():
        f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
for k, v in macros.items():
    print(f"  {k} = {v}")
