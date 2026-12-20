// Formal testbench: CV32E40P hardware loop with compressed instructions in the body.
//
// Program (built from symbolic constants, so one proof covers every layout):
//   [IRQ=1 only] 0x0 addi x2,x0,-2048 ; 0x4 csrrs x0,mie,x2 ; 0x8 csrsi mstatus,8
//   P+0x0  addi  x1, x0, CNT          CNT in 1..CMAX               (P = 12 if IRQ else 0)
//   P+0x4  cv.setup 0, x1, UIMM       loop 0: start P+8, end P+8+B
//   P+0x8  body: N instructions; slot i is 32-bit if SZ[i] else 16-bit;
//          32-bit kinds: addi x5,x5,1 | mulh x7,x7,x7 (multi-cycle) | cv.lw x11,4(x12!) | lw x10,0(x0)
//          16-bit kinds: c.addi x6,1  | c.mv x8,x9                  | c.lw x10,0(x8)    | c.add x6,x7
//          (KW=1: first two kinds only; KW=2: all four)
//   END    jal x0, 0                  self-loop
//   0x100-0x1ff mret (interrupt handlers, vectored mtvec at 0x100)
//   0x200-0x2ff dret (debug entry, dm_halt_addr 0x200)
// RELAX=1 assumes the relaxed rule: last two body instructions 32-bit, B a multiple of 4.
// RELAX=0 assumes B a multiple of 4 but breaks the rule (negative control).
// FIXED=1 fixes the program (SZV, KINDV, CNTV); otherwise layout, kinds and count are symbolic.
//
// Instruction and data ports: OBI with arbitrary grant and response delays, in order;
// the checker also asserts that neither has more than 4 requests outstanding (so the
// 4-entry address queue never overflows). Read data on the data port is 0.
// GNT1=1 grants every instruction request at once. WMAX>0 bounds every delay to WMAX cycles.
// IRQ=1: machine external interrupt (irq_i[11]) arbitrary in every cycle.
// DBG=1: debug request arbitrary in every cycle.
// Reset is low in cycle 0 only.
//
// Checker: every instruction leaving decode (fv_issue) outside the handlers (0x100-0x3ff)
// must be at the expected PC: the prologue, then the body CNT times, then END. An interrupt
// or debug entry is taken from decode without issuing that instruction, and the handler
// returns to it, so the expected sequence is the same with or without them.
// TDONE>0 also asserts END has issued by cycle TDONE. GAP>0 (with WMAX>0, no IRQ or DBG) asserts
// that until END issues, no GAP consecutive cycles pass without an issue: with the sequence
// fixed and finite, the program then terminates.
module fv_top #(
    parameter N = 4,
    parameter CMAX = 3,
    parameter RELAX = 1,
    parameter WMAX = 0,
    parameter TDONE = 0,
    parameter FIXED = 0,          // 1: program fixed by SZV, KINDV, CNTV (only memory timing symbolic)
    parameter SZV = 0,
    parameter KINDV = 0,
    parameter CNTV = 1,
    parameter GNT1 = 0,           // 1: every request granted at once (only response delays symbolic)
    parameter IRQ = 0,
    parameter KW = 1,             // kind bits per slot: 1 = addi/mulh, c.addi/c.mv; 2 adds loads
    parameter WIT = 0,            // witness mode: 1 complete run, 2 with an interrupt taken in the body, 3 with debug entry in the body,
                                  // 4 interrupt taken at the second-to-last body instruction, 5 debug entry at the last one,
                                  // both with iterations left (so the return must still loop back)
    parameter DBG = 0,
    parameter GAP = 0             // >0: with WMAX>0, an instruction issues at least every GAP cycles until END
) (
    input clk
`ifndef FORMAL
    // simulation (Verilator): program, memory timing, irq and debug from the driver; checks as outputs
    , input [N-1:0] sim_sz, input [KW*N-1:0] sim_kind, input [2:0] sim_cnt, input sim_g, input sim_r,
    input sim_irq, input sim_dbg, input sim_dg, input sim_dr,
    output sim_bad, output sim_done, output sim_valid, output [7:0] sim_cyc, output [2:0] sim_qn,
    output sim_irq_body, output sim_dbg_body
`endif
);
  // ---------------- symbolic program ----------------
`ifdef FORMAL
  (* anyconst *) reg [N-1:0] sz_any;     // 1 = 32-bit
  (* anyconst *) reg [KW*N-1:0] kind_any;
  (* anyconst *) reg [2:0]   cnt_any;
`else
  wire [N-1:0] sz_any = sim_sz;
  wire [KW*N-1:0] kind_any = sim_kind;
  wire [2:0] cnt_any = sim_cnt;
`endif
  wire [N-1:0] sz   = FIXED ? SZV[N-1:0]   : sz_any;
  wire [KW*N-1:0] kind = FIXED ? KINDV[KW*N-1:0] : kind_any;
  wire [2:0]   cnt  = FIXED ? CNTV[2:0]    : cnt_any;

  localparam [31:0] P = IRQ ? 32'd12 : 32'd0;     // prologue length in bytes
  localparam integer NPRO = IRQ ? 5 : 2;          // instructions before the body
  wire [8*(N+1)-1:0] offv;      // offv[8*i +: 8] = byte offset of slot i in the body
  assign offv[7:0] = 8'd0;
  genvar gi;
  generate for (gi = 0; gi < N; gi = gi + 1) begin : g_off
    assign offv[8*(gi+1) +: 8] = offv[8*gi +: 8] + (sz[gi] ? 8'd4 : 8'd2);
  end endgenerate
  wire [7:0]  B     = offv[8*N +: 8];
  wire [31:0] START = P + 32'd8;
  wire [31:0] END   = START + B;
  wire [11:0] UIMM  = 12'd1 + (B >> 2);

  wire valid = (cnt >= 1 && cnt <= CMAX) && (B[1:0] == 2'b00)
             && (RELAX ? (sz[N-1] && sz[N-2]) : !(sz[N-1] && sz[N-2]));
`ifdef FORMAL
  always @* assume (valid);
`endif

  localparam [31:0] ADDI = 32'h00128293;                                       // addi x5,x5,1
  localparam [31:0] MULH = {7'b0000001, 5'd7, 5'd7, 3'b001, 5'd7, 7'h33};     // mulh x7,x7,x7
  localparam [15:0] CADDI = 16'h0305;                                          // c.addi x6,1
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
  endfunction                                          // c.mv x8,x9
  localparam [31:0] E0 = 32'h80000113;                                         // addi x2,x0,-2048
  localparam [31:0] E1 = 32'h30412073;                                         // csrrs x0,mie,x2
  localparam [31:0] E2 = 32'h30046073;                                         // csrrsi x0,mstatus,8
  localparam [31:0] MRET = 32'h30200073;
  localparam [31:0] DRET = 32'h7b200073;
  wire [31:0] W0 = {9'd0, cnt, 5'd0, 3'b000, 5'd1, 7'h13};                     // addi x1,x0,cnt
  wire [31:0] W1 = {UIMM, 5'd1, 3'b100, 5'd14, 7'h2b};                         // cv.setup 0,x1,UIMM

  // instruction word at a word-aligned address outside the body
  function [31:0] word;
    input [31:0] a;
    begin
      if (IRQ && a == 32'd0) word = E0;
      else if (IRQ && a == 32'd4) word = E1;
      else if (IRQ && a == 32'd8) word = E2;
      else if (a == P) word = W0;
      else if (a == P + 32'd4) word = W1;
      else if (a >= 32'h100 && a < 32'h200) word = MRET;
      else if (a >= 32'h200 && a < 32'h300) word = DRET;
      else word = 32'h0000006f;                                                // jal x0,0
    end
  endfunction

  // halfword at byte address h
  function [15:0] hw;
    input [31:0] h;
    integer k;
    reg [31:0] rel, e, wd;
    begin
      if (h < START || h >= END) begin
        wd = word({h[31:2], 2'b00});
        hw = h[1] ? wd[31:16] : wd[15:0];
      end else begin
        hw = 16'h0001;   // c.nop; never selected for a valid layout
        rel = h - START;
        for (k = 0; k < N; k = k + 1) begin
          e = e32(kd(k));
          if (sz[k] && rel == offv[8*k +: 8])        hw = e[15:0];
          if (sz[k] && rel == offv[8*k +: 8] + 2)    hw = e[31:16];
          if (!sz[k] && rel == offv[8*k +: 8])       hw = e16(kd(k));
        end
      end
    end
  endfunction

  // ---------------- reset: low in cycle 0 only ----------------
  reg rst_n = 1'b0;
  always @(posedge clk) rst_n <= 1'b1;

  // ---------------- instruction port (OBI), interrupt, debug ----------------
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

  // bounded delays for the progress check
  reg [3:0] gw = 0, rw = 0, dgw = 0, drw = 0;
  always @(posedge clk) begin
    gw  <= (instr_req && !instr_gnt) ? gw + 4'd1 : 4'd0;
    rw  <= (qn != 3'd0 && !instr_rvalid) ? rw + 4'd1 : 4'd0;
    dgw <= (data_req && !data_gnt) ? dgw + 4'd1 : 4'd0;
    drw <= (dn != 3'd0 && !data_rvalid) ? drw + 4'd1 : 4'd0;
  end
`ifdef FORMAL
  always @* if (WMAX > 0) begin
    if (instr_req && gw >= WMAX) assume (g);
    if (qn != 3'd0 && rw >= WMAX) assume (r);
    if (data_req && dgw >= WMAX) assume (dg);
    if (dn != 3'd0 && drw >= WMAX) assume (dr);
  end
`endif

  // ---------------- core ----------------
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
  reg [2:0]  ph = 3'd0;     // 0: prologue, 2: body, 3: expect END, 4: done
  reg [2:0]  pi = 3'd0;     // prologue instruction
  reg [3:0]  s  = 4'd0;     // body slot
  reg [2:0]  it = 3'd0;     // iterations completed
  reg [7:0]  cyc = 8'd0;
  reg [31:0] exp_pc;
  always @* begin
    case (ph)
      3'd0: exp_pc = {27'd0, pi, 2'b00};
      3'd2: exp_pc = START + offv[8*s +: 8];
      default: exp_pc = END;
    endcase
  end
  wire hnd = pc_id >= 32'h100 && pc_id < 32'h400;     // handler: not part of the sequence
  wire chk = rst_n && issue && !hnd && ph != 3'd4;

  always @(posedge clk) begin
    if (cyc != 8'hff) cyc <= cyc + 8'd1;
    if (chk) begin
      case (ph)
        3'd0: if (pi == NPRO - 1) ph <= 3'd2; else pi <= pi + 3'd1;
        3'd2: if (s == N - 1) begin
                s <= 4'd0;
                if (it + 3'd1 == cnt) ph <= 3'd3; else it <= it + 3'd1;
              end else s <= s + 4'd1;
        3'd3: ph <= 3'd4;
        default: ;
      endcase
    end
  end

  wire bad = chk && pc_id != exp_pc;
  reg [7:0] since = 8'd0;   // cycles since the last issue or reset
  always @(posedge clk) since <= (!rst_n || issue || ph == 3'd4) ? 8'd0 : (since == 8'hff ? since : since + 8'd1);
  // handler entered from inside the loop body (for the covers)
  reg irq_seen = 1'b0, dbg_seen = 1'b0;
  always @(posedge clk) begin
    if (issue && pc_id[31:8] == 24'h1 && ph == 3'd2) irq_seen <= 1'b1;
    if (issue && pc_id[31:8] == 24'h2 && ph == 3'd2) dbg_seen <= 1'b1;
  end
  reg irq_sl = 1'b0, dbg_l = 1'b0;   // handler entered at the second-to-last / last slot, iterations left
  always @(posedge clk) begin
    if (issue && pc_id[31:8] == 24'h1 && ph == 3'd2 && s == N - 2 && it + 3'd1 < cnt) irq_sl <= 1'b1;
    if (issue && pc_id[31:8] == 24'h2 && ph == 3'd2 && s == N - 1 && it + 3'd1 < cnt) dbg_l <= 1'b1;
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
      if (WIT == 1) assert (!(ph == 3'd4));
      if (WIT == 2) assert (!(ph == 3'd4 && irq_seen));
      if (WIT == 3) assert (!(ph == 3'd4 && dbg_seen));
      if (WIT == 4) assert (!(ph == 3'd4 && irq_sl));
      if (WIT == 5) assert (!(ph == 3'd4 && dbg_l));
    end
    if (TDONE > 0 && cyc >= TDONE) assert (ph == 3'd4);
    if (GAP > 0) assert (since < GAP);
    cover (ph == 3'd4);
    if (IRQ) cover (ph == 3'd4 && irq_seen);
    if (DBG) cover (ph == 3'd4 && dbg_seen);
  end
`else
  assign sim_bad = bad, sim_done = (ph == 3'd4), sim_valid = valid, sim_cyc = cyc, sim_qn = dn > qn ? dn : qn;
  // handler entered while the checker is in the body (counted by the driver)
  assign sim_irq_body = issue && pc_id[31:8] == 24'h1 && ph == 3'd2;
  assign sim_dbg_body = issue && pc_id[31:8] == 24'h2 && ph == 3'd2;
`endif
endmodule
