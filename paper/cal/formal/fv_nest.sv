// Formal testbench: CV32E40P nested hardware loops with compressed instructions in both bodies.
//
// Program (P = 12 if IRQ else 0; the IRQ prologue is the one in fv_top.sv):
//   P+0x0  addi x1, x0, C1
//   P+0x4  cv.setup 1, x1, U1         outer loop 1: start P+8, end END
//   P+0x8  outer prefix: NA slots (A bytes)
//   SA     addi x2, x0, C0
//   SA+4   cv.setup 0, x2, U0         inner loop 0: start SA+8, end E0
//   SA+8   inner body: NB slots (Bn bytes)
//   E0     outer tail: NC slots (Ct bytes)
//   END    jal x0, 0
//   0x100-0x1ff mret, 0x200-0x2ff dret
// Slots are numbered 0..NS-1 over prefix, inner body and tail; slot i is 32-bit if SZ[i],
// with kinds as in fv_top.sv (KW, data port and port assertions as there). A, Bn and Ct are multiples of 4 (setup and loop bounds aligned).
// RELAX=1: the last two inner-body and the last two tail instructions are 32-bit.
// RELAX=2: inner rule broken, tail rule kept.  RELAX=3: tail rule broken, inner rule kept.
// Checker: as fv_top.sv, against the nested sequence.
module fv_nest #(
    parameter NA = 1,
    parameter NB = 4,
    parameter NC = 2,
    parameter C0MAX = 2,
    parameter C1MAX = 2,
    parameter RELAX = 1,
    parameter GNT1 = 0,
    parameter IRQ = 0,
    parameter KW = 1,             // kind bits per slot: 1 = addi/mulh, c.addi/c.mv; 2 adds loads
    parameter WIT = 0,            // witness mode: 1 complete run, 2 with an interrupt taken in the body, 3 with debug entry in the body
    parameter DBG = 0
) (
    input clk
`ifndef FORMAL
    , input [NA+NB+NC-1:0] sim_sz, input [KW*(NA+NB+NC)-1:0] sim_kind, input [2:0] sim_cnt, input [2:0] sim_cnt1,
    input sim_g, input sim_r, input sim_irq, input sim_dbg, input sim_dg, input sim_dr,
    output sim_bad, output sim_done, output sim_valid, output [7:0] sim_cyc, output [2:0] sim_qn,
    output sim_irq_body, output sim_dbg_body
`endif
);
  localparam NS = NA + NB + NC;
`ifdef FORMAL
  (* anyconst *) reg [NS-1:0] sz;
  (* anyconst *) reg [KW*NS-1:0] kind;
  (* anyconst *) reg [2:0]    c0;
  (* anyconst *) reg [2:0]    c1;
`else
  wire [NS-1:0] sz = sim_sz;
  wire [KW*NS-1:0] kind = sim_kind;
  wire [2:0] c0 = sim_cnt, c1 = sim_cnt1;
`endif

  localparam [31:0] P = IRQ ? 32'd12 : 32'd0;
  localparam integer NPRO = IRQ ? 5 : 2;

  // byte offset of every slot within its region; off[8*i +: 8]
  wire [8*NS-1:0] off;
  wire [7:0] A, Bn, Ct;
  genvar gi;
  generate
    for (gi = 0; gi < NS; gi = gi + 1) begin : g_off
      if (gi == 0 || gi == NA || gi == NA + NB) begin : g_first
        assign off[8*gi +: 8] = 8'd0;
      end else begin : g_next
        assign off[8*gi +: 8] = off[8*(gi-1) +: 8] + (sz[gi-1] ? 8'd4 : 8'd2);
      end
    end
  endgenerate
  function [7:0] len;   // bytes of the region that ends with slot last (first..last)
    input integer last;
    begin
      len = off[8*last +: 8] + (sz[last] ? 8'd4 : 8'd2);
    end
  endfunction
  assign A  = (NA > 0) ? len(NA - 1) : 8'd0;
  assign Bn = len(NA + NB - 1);
  assign Ct = len(NS - 1);

  wire [31:0] S1  = P + 32'd8;          // outer start
  wire [31:0] SA  = S1 + A;             // addi x2
  wire [31:0] S0  = SA + 32'd8;         // inner start
  wire [31:0] E0  = S0 + Bn;
  wire [31:0] END = E0 + Ct;
  wire [11:0] U1 = (END - (P + 32'd4)) >> 2;
  wire [11:0] U0 = (E0 - (SA + 32'd4)) >> 2;

  wire inner_ok = sz[NA+NB-1] && sz[NA+NB-2];
  wire tail_ok  = sz[NS-1] && sz[NS-2];
  wire valid = (c0 >= 1 && c0 <= C0MAX) && (c1 >= 1 && c1 <= C1MAX)
             && A[1:0] == 2'b00 && Bn[1:0] == 2'b00 && Ct[1:0] == 2'b00
             && (RELAX == 1 ? (inner_ok && tail_ok) :
                 RELAX == 2 ? (!inner_ok && tail_ok) : (inner_ok && !tail_ok));
`ifdef FORMAL
  always @* assume (valid);
`endif

  localparam [31:0] ADDI = 32'h00128293;
  localparam [31:0] MULH = {7'b0000001, 5'd7, 5'd7, 3'b001, 5'd7, 7'h33};
  localparam [15:0] CADDI = 16'h0305;
  localparam [15:0] CMV   = 16'h8426;
  localparam [31:0] CVLW = 32'h0046258b;                                       // cv.lw x11,4(x12!)
  localparam [31:0] LW   = 32'h00002503;                                       // lw x10,0(x0)
  localparam [15:0] CLW  = 16'h4008;                                           // c.lw x10,0(x8)
  localparam [15:0] CADD = 16'h931e;                                           // c.add x6,x7
  function [31:0] e32;
    input [1:0] k;
    e32 = k == 2'd0 ? ADDI : k == 2'd1 ? MULH : k == 2'd2 ? CVLW : LW;
  endfunction
  function [15:0] e16;
    input [1:0] k;
    e16 = k == 2'd0 ? CADDI : k == 2'd1 ? CMV : k == 2'd2 ? CLW : CADD;
  endfunction
  function [1:0] kd;   // kind of slot i
    input integer i;
    kd = KW == 1 ? {1'b0, kind[i]} : kind[2*i +: 2];
  endfunction
  localparam [31:0] E0W = 32'h80000113, E1W = 32'h30412073, E2W = 32'h30046073;
  localparam [31:0] MRET = 32'h30200073, DRET = 32'h7b200073;
  wire [31:0] W0 = {9'd0, c1, 5'd0, 3'b000, 5'd1, 7'h13};      // addi x1,x0,c1
  wire [31:0] W1 = {U1, 5'd1, 3'b100, 5'd15, 7'h2b};           // cv.setup 1,x1,U1
  wire [31:0] W2 = {9'd0, c0, 5'd0, 3'b000, 5'd2, 7'h13};      // addi x2,x0,c0
  wire [31:0] W3 = {U0, 5'd2, 3'b100, 5'd14, 7'h2b};           // cv.setup 0,x2,U0

  function [31:0] word;
    input [31:0] a;
    begin
      if (IRQ && a == 32'd0) word = E0W;
      else if (IRQ && a == 32'd4) word = E1W;
      else if (IRQ && a == 32'd8) word = E2W;
      else if (a == P) word = W0;
      else if (a == P + 32'd4) word = W1;
      else if (a == SA) word = W2;
      else if (a == SA + 32'd4) word = W3;
      else if (a >= 32'h100 && a < 32'h200) word = MRET;
      else if (a >= 32'h200 && a < 32'h300) word = DRET;
      else word = 32'h0000006f;
    end
  endfunction

  function [15:0] slot_hw;   // halfword at byte rel of region starting at slot first..last
    input [31:0] rel;
    input integer first, last;
    integer k;
    reg [31:0] e;
    begin
      slot_hw = 16'h0001;
      for (k = first; k <= last; k = k + 1) begin
        e = e32(kd(k));
        if (sz[k] && rel == off[8*k +: 8])        slot_hw = e[15:0];
        if (sz[k] && rel == off[8*k +: 8] + 2)    slot_hw = e[31:16];
        if (!sz[k] && rel == off[8*k +: 8])       slot_hw = e16(kd(k));
      end
    end
  endfunction

  function [15:0] hw;
    input [31:0] h;
    reg [31:0] wd;
    begin
      if (NA > 0 && h >= S1 && h < SA) hw = slot_hw(h - S1, 0, NA - 1);
      else if (h >= S0 && h < E0)      hw = slot_hw(h - S0, NA, NA + NB - 1);
      else if (h >= E0 && h < END)     hw = slot_hw(h - E0, NA + NB, NS - 1);
      else begin
        wd = word({h[31:2], 2'b00});
        hw = h[1] ? wd[31:16] : wd[15:0];
      end
    end
  endfunction

  reg rst_n = 1'b0;
  always @(posedge clk) rst_n <= 1'b1;

  wire        instr_req;
  wire [31:0] instr_addr;
`ifdef FORMAL
  (* anyseq *) reg g, r, irq_any, dbg_any;
`else
  wire g = sim_g, r = sim_r, irq_any = sim_irq, dbg_any = sim_dbg;
`endif
  wire irq = (IRQ != 0) && irq_any;
  // data port (OBI): arbitrary grant and response delays, in order; read data 0
`ifdef FORMAL
  (* anyseq *) reg dg, dr;
`else
  wire dg = sim_dg, dr = sim_dr;
`endif
  wire data_req;
  wire data_gnt = data_req & dg;
  reg  [2:0] dn = 3'd0;
  wire data_rvalid = (dn != 3'd0) & dr;
  always @(posedge clk)
    if (!rst_n) dn <= 3'd0;
    else dn <= dn + {2'b0, data_gnt} - {2'b0, data_rvalid};
  wire dbg = (DBG != 0) && dbg_any;
  reg [31:0] q0, q1, q2, q3;
  reg [2:0]  qn = 3'd0;
  wire instr_gnt    = instr_req & (g | (GNT1 != 0));
  wire instr_rvalid = (qn != 3'd0) & r;
  wire [31:0] instr_rdata = {hw({q0[31:2], 2'b10}), hw({q0[31:2], 2'b00})};

  always @(posedge clk) begin
    if (!rst_n) qn <= 3'd0;
    else begin
      case ({instr_req & instr_gnt, instr_rvalid})
        2'b10: begin
          case (qn) 3'd0: q0 <= instr_addr; 3'd1: q1 <= instr_addr; 3'd2: q2 <= instr_addr; default: q3 <= instr_addr; endcase
          qn <= qn + 3'd1;
        end
        2'b01: begin q0 <= q1; q1 <= q2; q2 <= q3; qn <= qn - 3'd1; end
        2'b11: begin
          case (qn)
            3'd1: q0 <= instr_addr;
            3'd2: begin q0 <= q1; q1 <= instr_addr; end
            3'd3: begin q0 <= q1; q1 <= q2; q2 <= instr_addr; end
            default: begin q0 <= q1; q1 <= q2; q2 <= q3; q3 <= instr_addr; end
          endcase
        end
        default: ;
      endcase
    end
  end

  wire [31:0] pc_id;
  wire        issue;
  cv32e40p_core #(.COREV_PULP(1)) dut (
      .fv_pc_id(pc_id), .fv_issue(issue),
      .clk_i(clk), .rst_ni(rst_n), .pulp_clock_en_i(1'b1), .scan_cg_en_i(1'b0),
      .boot_addr_i(32'h0), .mtvec_addr_i(32'h100), .dm_halt_addr_i(32'h200), .hart_id_i(32'h0),
      .dm_exception_addr_i(32'h300),
      .instr_req_o(instr_req), .instr_gnt_i(instr_gnt), .instr_rvalid_i(instr_rvalid),
      .instr_addr_o(instr_addr), .instr_rdata_i(instr_rdata),
      .data_req_o(data_req), .data_gnt_i(data_gnt), .data_rvalid_i(data_rvalid), .data_we_o(), .data_be_o(),
      .data_addr_o(), .data_wdata_o(), .data_rdata_i(32'h0),
      .apu_busy_o(), .apu_req_o(), .apu_gnt_i(1'b0), .apu_operands_o(), .apu_op_o(), .apu_flags_o(),
      .apu_rvalid_i(1'b0), .apu_result_i(32'h0), .apu_flags_i(5'h0),
      .irq_i({20'h0, irq, 11'h0}), .irq_ack_o(), .irq_id_o(),
      .debug_req_i(dbg), .debug_havereset_o(), .debug_running_o(), .debug_halted_o(),
      .fetch_enable_i(1'b1), .core_sleep_o());

  // ---------------- checker ----------------
  // ph 0 prologue, 1 prefix, 2 addi x2, 3 setup 0, 4 inner, 5 tail, 6 END, 7 done
  reg [2:0] ph = 3'd0, pi = 3'd0, it0 = 3'd0, it1 = 3'd0;
  reg [3:0] s = 4'd0;
  reg [7:0] cyc = 8'd0;
  reg [31:0] exp_pc;
  always @* begin
    case (ph)
      3'd0: exp_pc = {27'd0, pi, 2'b00};
      3'd1: exp_pc = S1 + off[8*s +: 8];
      3'd2: exp_pc = SA;
      3'd3: exp_pc = SA + 32'd4;
      3'd4: exp_pc = S0 + off[8*(NA + s) +: 8];
      3'd5: exp_pc = E0 + off[8*(NA + NB + s) +: 8];
      default: exp_pc = END;
    endcase
  end
  wire hnd = pc_id >= 32'h100 && pc_id < 32'h400;
  wire chk = rst_n && issue && !hnd && ph != 3'd7;

  always @(posedge clk) begin
    if (cyc != 8'hff) cyc <= cyc + 8'd1;
    if (chk) begin
      case (ph)
        3'd0: if (pi == NPRO - 1) ph <= (NA > 0) ? 3'd1 : 3'd2; else pi <= pi + 3'd1;
        3'd1: if (s == NA - 1) begin s <= 4'd0; ph <= 3'd2; end else s <= s + 4'd1;
        3'd2: ph <= 3'd3;
        3'd3: ph <= 3'd4;
        3'd4: if (s == NB - 1) begin
                s <= 4'd0;
                if (it0 + 3'd1 == c0) begin it0 <= 3'd0; ph <= 3'd5; end else it0 <= it0 + 3'd1;
              end else s <= s + 4'd1;
        3'd5: if (s == NC - 1) begin
                s <= 4'd0;
                if (it1 + 3'd1 == c1) ph <= 3'd6;
                else begin it1 <= it1 + 3'd1; ph <= (NA > 0) ? 3'd1 : 3'd2; end
              end else s <= s + 4'd1;
        3'd6: ph <= 3'd7;
        default: ;
      endcase
    end
  end

  wire bad = chk && pc_id != exp_pc;
  // handler entered from inside the loop body (for the covers)
  reg irq_seen = 1'b0, dbg_seen = 1'b0;
  always @(posedge clk) begin
    if (issue && pc_id[31:8] == 24'h1 && ph >= 3'd1 && ph <= 3'd5) irq_seen <= 1'b1;
    if (issue && pc_id[31:8] == 24'h2 && ph >= 3'd1 && ph <= 3'd5) dbg_seen <= 1'b1;
  end
`ifdef FORMAL
  always @* begin
    if (WIT == 0) begin
      assert (!bad);
      assert (qn <= 3'd4 && dn <= 3'd4);   // port models never overflow
    end else begin
      // witness mode: a correct run is assumed; a counterexample is a run that reaches the goal
      assume (!bad);
      assume (qn <= 3'd4 && dn <= 3'd4);
      if (WIT == 1) assert (!(ph == 3'd7));
      if (WIT == 2) assert (!(ph == 3'd7 && irq_seen));
      if (WIT == 3) assert (!(ph == 3'd7 && dbg_seen));
    end
    cover (ph == 3'd7);
    if (IRQ) cover (ph == 3'd7 && irq_seen);
    if (DBG) cover (ph == 3'd7 && dbg_seen);
  end
`else
  assign sim_bad = bad, sim_done = (ph == 3'd7), sim_valid = valid, sim_cyc = cyc, sim_qn = dn > qn ? dn : qn;
  assign sim_irq_body = issue && pc_id[31:8] == 24'h1 && ph >= 3'd1 && ph <= 3'd5;
  assign sim_dbg_body = issue && pc_id[31:8] == 24'h2 && ph >= 3'd1 && ph <= 3'd5;
`endif
endmodule
