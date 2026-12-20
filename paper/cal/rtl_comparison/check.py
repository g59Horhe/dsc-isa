"""Regenerate all expected traces independently of the C++ driver."""
import csv
import itertools
import sys
from pathlib import Path

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "traces"
seen = {}
print("Core  Total   Count=1   Repeated, WW   Repeated, other")
for arch in ("CP", "PX", "RI", "FLEX", "BRV"):
    cv = arch in ("CP", "PX")
    br = arch == "BRV"
    def keys():
        for n in range(3, 9):
            for bits in itertools.product("CW", repeat=n):
                layout = "".join(bits)
                if cv and layout.count("C") % 2 or br and layout[-1] == "C":
                    continue
                for count in [1, 2, 3]:
                    for period in ([1] if br else [1, 2]):
                        yield layout, count, period
    required = set(keys())
    traces = seen[arch] = {}
    stats = [[0, 0] for _ in range(3)]
    with (root / (arch + ".csv")).open() as f:
        for row in csv.DictReader(f):
            layout, count, period = row["layout"], int(row["count"]), int(row["grant_period"])
            key = (layout, count, period)
            if row["arch"] != arch or key not in required:
                raise ValueError((arch, key, "unexpected or duplicate row"))
            required.remove(key)
            pcs = list(itertools.accumulate((2 if v == "C" else 4 for v in layout), initial=8))
            expected = [0, 4] + pcs[:-1] * count + [pcs[-1]]
            trace = traces[key] = list(map(int, row["observed_pcs"].split()))
            ok = trace == expected
            if (int(row["aligned"]) != int(pcs[-1] % 4 == 0) or int(row["ok"]) != int(ok)
                or ok != (not cv or count == 1 or layout.endswith("WW"))):
                raise ValueError((arch, key, expected, trace, "differs from saved result"))
            group = 0 if count == 1 else (1 if layout.endswith("WW") else 2)
            stats[group][0] += ok
            stats[group][1] += 1
    if required:
        raise ValueError((arch, len(required), "missing rows"))
    print(f"{arch:<6}{len(traces):5d}   " + "   ".join(f"{x}/{n}".ljust(13) for x,n in stats))
for first, second in (("CP","PX"), ("RI","FLEX")):
    if seen[first] != seen[second]:
        raise ValueError(f"Traces differ for {first} and {second}")
print("Checked",sum(map(len,seen.values())),"traces. CP = PX and RI = FLEX for every corresponding trace.")
