#!/usr/bin/env python3
"""Run the formal matrix (matrix.py) in runs/, at most PAR tasks at once, and write
results.txt. usage: run_formal.py [PAR] [name ...]   (default: all entries)
Exits 1 if any task's status differs from the expected one."""
import os, re, subprocess, sys, time
from matrix import M, CAP
HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)
env = dict(os.environ, PATH=os.path.expanduser("~/tools/oss-cad-suite/bin") + ":" + os.environ["PATH"])
par = int(sys.argv[1]) if len(sys.argv) > 1 else 2
want = set(sys.argv[2:])
todo = [m for m in M if not want or m[0] in want]
for name, top, params, mode, engine, exp in todo:
    for f in ("cv32e40p_fv.v", f"{top}.sv"):
        src, dst = os.path.join(HERE, f), os.path.join(RUNS, f)
        if not os.path.exists(dst) or open(src).read() != open(dst).read():
            open(dst, "w").write(open(src).read())
    subprocess.run([sys.executable, os.path.join(HERE, "gen.py"), name, mode, "80", engine, params, top],
                   cwd=RUNS, check=True)
    if mode == "prove" and exp == "PASS":   # proofs: capped (3 h default); a TIMEOUT is reported, never counted as proved
        f = os.path.join(RUNS, name + ".sby")
        s = open(f).read()   # read before opening for writing (open(f, "w") truncates first)
        open(f, "w").write(s.replace("multiclock off\n", f"multiclock off\ntimeout {CAP.get(name, 10800)}\n"))
    if mode == "cover":   # covers: deeper search
        s = open(os.path.join(RUNS, name + ".sby")).read().replace("depth 80", "depth 120")
        open(os.path.join(RUNS, name + ".sby"), "w").write(s)
procs, start = {}, {}
queue = sorted(todo, key=lambda m: (m[5] != "FAIL", m[3] != "cover"))   # quick ones first
while queue or procs:
    while queue and len(procs) < par:
        m = queue.pop(0)
        procs[m[0]] = subprocess.Popen(["sby", "-f", m[0] + ".sby"], cwd=RUNS, env=env,
                                       stdout=open(os.path.join(RUNS, m[0] + ".out"), "w"), stderr=subprocess.STDOUT)
        start[m[0]] = time.time()
    for n, p in list(procs.items()):
        if p.poll() is not None:
            del procs[n]
            print(f"{time.strftime('%H:%M:%S')} {n} finished", flush=True)
    time.sleep(5)
rows = []
for name, top, params, mode, engine, exp in M:
    out = os.path.join(RUNS, name + ".out")
    if not os.path.exists(out): continue
    log = open(out).read()
    st = re.search(r"DONE \((\w+), rc=", log)
    st = st.group(1) if st else "NONE"
    secs = re.search(r"Elapsed clock time \[H:MM:SS \(secs\)\]: \S+ \((\d+)\)", log)
    secs = int(secs.group(1)) if secs else -1
    step = re.findall(r"(?:failed assertion|reached cover statement).*?step (\d+)", log)
    verdict = "ok" if st == exp else "UNEXPECTED"
    rows.append((name, top, mode, exp, st, secs, ",".join(step), verdict, params))
with open(os.path.join(HERE, "results.txt"), "w") as f:
    f.write("# name | testbench | mode | expected | status | wall s | steps (cex/cover) | verdict | parameters\n")
    for r in rows: f.write(" | ".join(str(x) for x in r) + "\n")
print(open(os.path.join(HERE, "results.txt")).read())
sys.exit(1 if any(r[7] != "ok" for r in rows) else 0)
