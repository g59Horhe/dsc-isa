#!/usr/bin/env python3
"""Make cv32e40p_fv.v from the synthesis flow's sv2v output (syn/build/cv32e40p.v, same RTL
revision as the simulations): (1) the latch-based clock gate becomes a wire (the core never
sleeps in these programs: no wfi, no cluster gating); (2) cv32e40p_core gets two observation
outputs, fv_pc_id and fv_issue = id_valid & is_decoding (the tracer's issue condition)."""
import re, sys
src = open("../../../syn/build/cv32e40p.v").read()
cg = re.search(r"module cv32e40p_clock_gate \(.*?endmodule", src, re.S)
src = src.replace(cg[0], """module cv32e40p_clock_gate (clk_i, en_i, scan_cg_en_i, clk_o);
	input wire clk_i; input wire en_i; input wire scan_cg_en_i; output wire clk_o;
	assign clk_o = clk_i;   // formal copy: gating removed
endmodule""")
hdr = "module cv32e40p_core (\n\tclk_i,"
assert src.count(hdr) == 1
src = src.replace(hdr, "module cv32e40p_core (\n\tfv_pc_id,\n\tfv_issue,\n\tclk_i,")
anchor = "\twire is_decoding;\n"
i = src.index("module cv32e40p_core (")
j = src.index(anchor, i)
src = src[:j] + anchor + "\toutput wire [31:0] fv_pc_id;\n\toutput wire fv_issue;\n" + src[j + len(anchor):]
k = src.index("endmodule", i)
src = src[:k] + "\tassign fv_pc_id = pc_id;\n\tassign fv_issue = id_valid & is_decoding;\n" + src[k:]
open("cv32e40p_fv.v", "w").write(src)
print("wrote cv32e40p_fv.v")
