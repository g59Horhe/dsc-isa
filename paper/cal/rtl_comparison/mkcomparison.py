"""Check the saved traces before generating the CAL table and example."""
from pathlib import Path
from check import seen

gen = Path(__file__).resolve().parents[1] / "gen"
gen.mkdir(exist_ok=True)
grid = []
layout_counts = set()
suffixes = ("WW", "CW", "WC", "CC")
for core, name in (("CP", "CV32E40P"), ("PX", "CV32E40PX"), ("RI", "RI5CY"),
                   ("FLEX", "Flex-V"), ("BRV", "BRV32P")):
    cells = []
    for suffix in suffixes:
        matches = []
        layouts = set()
        for (layout, count, period), pcs in seen[core].items():
            if count < 2 or layout.count("C") % 2 or not layout.endswith(suffix):
                continue
            layouts.add(layout)
            # check.py already validated each address. Count full traces here.
            matches.append(len(pcs) == 3 + count * len(layout))
        if matches:
            layout_counts.add(len(layouts))
        cells.append(f"{sum(matches)}/{len(matches)}" if matches else "---")
    grid.append(name + " & " + " & ".join(cells) + r" \\")
    for layout, body in (("CCWW", [8, 10, 12, 16]), ("CWCW", [8, 10, 14, 16])):
        trips = 1 if layout == "CWCW" and core in ("CP", "PX") else 3
        if seen[core][layout, 3, 1] != [0, 4] + trips * body + [20]:
            raise ValueError(f"Revisit the example for {core} {layout}")
header = [r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
          r"Core & WW & CW & WC & CC \\", r"\midrule"]
(gen / "tab_comparison.tex").write_text("\n".join(header + grid + [r"\bottomrule", r"\end{tabular}"]) + "\n")
total = sum(map(len, seen.values()))
if len(layout_counts) != 1:
    raise ValueError("Layout counts differ between table cells.")
(gen / "comparison.tex").write_text(
    r"\newcommand{\CrossTraces}{" + f"{total:,}".replace(",", "{,}") + "}\n"
    + r"\newcommand{\CrossLayouts}{" + str(layout_counts.pop()) + "}\n")
