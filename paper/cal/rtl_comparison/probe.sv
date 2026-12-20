// RV32 hardware loop probe. External inputs not used for this test are held at zero.
module cluster_clock_gating(input logic clk_i, en_i, test_en_i, output logic clk_o);
  assign clk_o = clk_i; // test_en_i is tied high in both instances that use this cell
endmodule
module probe(input logic clk,rst_n,input logic gnt,valid,input logic[31:0] rdata,
 output logic req,output logic[31:0] addr,pc,output logic issue);
`ifdef BRV
  brv32p_core dut(.clk(clk),.rst_n(rst_n),.imem_addr(addr),.imem_rd(req),.imem_rdata(rdata),.imem_ready(1'b1),
    .dmem_ready(1'b1),.dmem_rdata('0),.ext_irq(1'b0),.timer_irq(1'b0),.retire_valid(issue),.retire_pc(pc));
`else
`ifdef PX
  cv32e40px_core #(.COREV_PULP(1)) dut(
`elsif CP
  cv32e40p_core #(.COREV_PULP(1)) dut(
`else
  riscv_core #(.PULP_CLUSTER(0),.N_EXT_PERF_COUNTERS(1),.USE_PMP(0)) dut(
    .clock_en_i(1'b1),.test_en_i(1'b1),.fregfile_disable_i(1'b0),.core_id_i('0),.cluster_id_i('0),
    .apu_master_gnt_i('0),.apu_master_valid_i('0),.apu_master_result_i('0),.apu_master_flags_i('0),
    .irq_id_i('0),.irq_sec_i('0),.ext_perf_counters_i('0),
`ifdef FLEX
    .setback_i('0),.debug_resume_i('0),.recover_i('0),.regfile_waddr_a_i('0),.regfile_wdata_a_i('0),
    .regfile_we_a_i('0),.regfile_waddr_b_i('0),.regfile_wdata_b_i('0),.regfile_we_b_i('0),
    .pc_recover_i('0),.recovery_program_counter_i('0),.recovery_branch_i('0),.recovery_branch_addr_i('0),
    .recovery_mstatus_i('0),.recovery_mtvec_i('0),.recovery_mscratch_i('0),.recovery_mepc_i('0),.recovery_mcause_i('0),
`endif
`endif
`ifdef PX
    .x_compressed_ready_i('0),.x_compressed_resp_i('0),.x_issue_ready_i('0),.x_issue_resp_i('0),
    .x_mem_valid_i('0),.x_mem_req_i('0),.x_result_valid_i('0),.x_result_i('0),
`endif
`ifdef CV
    .pulp_clock_en_i(1'b1),.scan_cg_en_i(1'b1),.mtvec_addr_i('0),.dm_halt_addr_i('0),
    .hart_id_i('0),.dm_exception_addr_i('0),.apu_gnt_i('0),.apu_rvalid_i('0),.apu_result_i('0),.apu_flags_i('0),
`endif
    .clk_i(clk),.rst_ni(rst_n),.boot_addr_i('0),.instr_req_o(req),.instr_addr_o(addr),
    .instr_gnt_i(gnt),.instr_rvalid_i(valid),.instr_rdata_i(rdata),.data_gnt_i('0),.data_rvalid_i('0),.data_rdata_i('0),
    .irq_i('0),.debug_req_i('0),.fetch_enable_i(1'b1));
  assign pc = dut.pc_id;
  assign issue = dut.id_valid && dut.is_decoding;
`endif
endmodule
