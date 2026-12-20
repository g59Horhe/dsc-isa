// Verilator harness for CV32E40P.
//
// Memory: one flat array behind both ports. Protocol is req/gnt/rvalid.
// With --wait 0 a granted request returns the next cycle. With --wait N the
// response is delayed N further cycles and the port refuses new grants while
// a response is outstanding.
//
// Magic addresses (stores):
//   0x10000000  halt, report the stored word
//   0x10000004  start cycle counter
//   0x10000008  stop cycle counter
//   0x1000000C  report an auxiliary word (printed as AUX <n>)
//
// --wait N   wait states on the data port (and on the instruction port
//            unless --iwait is given)
// --iwait N  wait states on the instruction port only
// --icache SIZE LINE  direct-mapped instruction cache model, SIZE and LINE in
//            bytes; a hit answers with zero wait, a miss waits --iwait (or
//            --wait) cycles and fills the line. Hit/miss counts are reported.
//
// While the cycle counter runs, the harness counts data-port reads and
// writes and instruction-port fetches (32-bit words), reported on the
// MEASURED line. An unaligned word load from the core shows as two reads.
//
// EVENTS line: the core's own performance-counter event signals, integrated by
// the harness over the same window as the cycle count, in the same binary. The
// evN numbering follows sw/bench.h PERF_EVENT; reading the CSR counter instead
// needs a separately compiled, instrumented binary, whose code and layout can
// differ from the measured one.
//
// Gate-level builds (-DGATE, make gate): the core is a flattened gate-level netlist
// (syn/gate_netlist.sh), which has no internal RTL signals, so there is no EVENTS line.
// With -DTRACE (make gate), --fst <file> records every net of the core's top module at both clock
// edges of each cycle inside the measured window only, for switching-activity (power) analysis.

#include <map>
#include <verilated.h>
#include "Vcv32e40p_core.h"
#ifndef GATE
#include "Vcv32e40p_core___024root.h"
#endif
#ifdef TRACE
#include <verilated_fst_c.h>
#endif
#include <cstdio>
#include <cstdlib>
#include <cstring>

static const uint32_t MEM_WORDS   = 64 * 1024 / 4;
static const uint32_t BOOT_ADDR   = 0x00000080;
static const uint32_t MAGIC_HALT  = 0x10000000;
static const uint32_t MAGIC_START = 0x10000004;
static const uint32_t MAGIC_STOP  = 0x10000008;
static const uint32_t MAGIC_AUX   = 0x1000000C;   // store -> print as AUX (perf counter deltas etc.)

static uint32_t mem[MEM_WORDS];

static inline bool in_range(uint32_t addr) { return (addr >> 2) < MEM_WORDS; }

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);

    const char* hexfile = nullptr;
    uint64_t max_cycles = 100000;
    uint32_t wait_states = 0; uint32_t iwait = 0xFFFFFFFFu;
    uint32_t ic_size = 0, ic_line = 16; uint64_t ic_hit = 0, ic_miss = 0; uint64_t n_dread=0, n_dwrite=0, n_ifetch=0;
    // --redir <file>: histogram of non-sequential instruction fetches (branch, jump and hardware-loop
    // targets, by word address) while counting; results/align_term.py pairs it with the ELF to count
    // redirects whose target's first 32-bit instruction sits at an address 2 mod 4 (aligner penalty).
    const char* redir_file = nullptr; std::map<uint32_t, uint64_t> redirs; uint32_t last_ia = 0; bool last_ia_valid = false;
    // --redir-pc <file>: histogram of redirect targets by exact (halfword) address, from the IF stage's own
    // branch request and target while counting: every branch, jump and hardware-loop redirect the core
    // takes, including those the bus cannot see. RTL builds only.
    const char* redirpc_file = nullptr; std::map<uint32_t, uint64_t> redirpcs;
    const char* fst_file = nullptr; uint64_t fst_hp = 1;   // --fst-hp: half clock period in ps, so trace times are real time (1 ps timescale)
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--hex")    && i + 1 < argc) hexfile = argv[++i];
        if (!strcmp(argv[i], "--cycles") && i + 1 < argc) max_cycles = strtoull(argv[++i], nullptr, 0);
        if (!strcmp(argv[i], "--wait")   && i + 1 < argc) wait_states = (uint32_t)strtoul(argv[++i], nullptr, 0);
        if (!strcmp(argv[i], "--iwait")  && i + 1 < argc) iwait = (uint32_t)strtoul(argv[++i], nullptr, 0);
        if (!strcmp(argv[i], "--redir")  && i + 1 < argc) redir_file = argv[++i];
        if (!strcmp(argv[i], "--redir-pc") && i + 1 < argc) redirpc_file = argv[++i];
#ifdef TRACE
        if (!strcmp(argv[i], "--fst")    && i + 1 < argc) fst_file = argv[++i];
        if (!strcmp(argv[i], "--fst-hp") && i + 1 < argc) fst_hp = strtoull(argv[++i], nullptr, 0);
#endif
        if (!strcmp(argv[i], "--icache") && i + 2 < argc) { ic_size = (uint32_t)strtoul(argv[++i], nullptr, 0); ic_line = (uint32_t)strtoul(argv[++i], nullptr, 0); }
    }
    if (iwait == 0xFFFFFFFFu) iwait = wait_states;
    // Direct-mapped I-cache: one tag per line, valid bit in tag[31].
    uint32_t ic_sets = (ic_size && ic_line) ? ic_size / ic_line : 0;
    uint32_t* ic_tag = ic_sets ? new uint32_t[ic_sets]() : nullptr;
    if (!hexfile) { fprintf(stderr, "usage: %s --hex <f> [--cycles N] [--wait N]\n", argv[0]); return 1; }

    memset(mem, 0, sizeof(mem));
    FILE* f = fopen(hexfile, "r");
    if (!f) { fprintf(stderr, "cannot open %s\n", hexfile); return 1; }
    char line[256];
    uint32_t idx = BOOT_ADDR >> 2;
    while (fgets(line, sizeof(line), f)) {
        if (line[0]=='\0'||line[0]=='\n'||line[0]=='#'||line[0]=='/') continue;
        mem[idx++] = (uint32_t)strtoul(line, nullptr, 16);
    }
    fclose(f);
    printf("loaded %u words at 0x%08x\n", idx - (BOOT_ADDR >> 2), BOOT_ADDR);

    Vcv32e40p_core* dut = new Vcv32e40p_core;
#ifdef TRACE
    VerilatedFstC* tfp = nullptr;
    if (fst_file) { Verilated::traceEverOn(true); tfp = new VerilatedFstC; dut->trace(tfp, 2); tfp->open(fst_file); }   // depth 2: TOP and the core's nets, not the cell models' internals
#endif
    dut->clk_i=0; dut->rst_ni=0; dut->pulp_clock_en_i=1; dut->scan_cg_en_i=0;
    dut->boot_addr_i=BOOT_ADDR; dut->mtvec_addr_i=0; dut->dm_halt_addr_i=0;
    dut->hart_id_i=0; dut->dm_exception_addr_i=0; dut->irq_i=0;
    dut->debug_req_i=0; dut->fetch_enable_i=0;
    dut->instr_gnt_i=0; dut->instr_rvalid_i=0; dut->instr_rdata_i=0;
    dut->data_gnt_i=0; dut->data_rvalid_i=0; dut->data_rdata_i=0;
    dut->apu_gnt_i=0; dut->apu_rvalid_i=0; dut->apu_result_i=0; dut->apu_flags_i=0;

    uint64_t ev[11] = {0};   // ev1..ev10 as in sw/bench.h
    int i_delay = -1; uint32_t i_data = 0;
    int d_delay = -1; uint32_t d_data = 0;
    uint64_t cycle = 0;
    bool halted = false; uint32_t halt_value = 0;
    bool counting = false; uint64_t count_start = 0, measured = 0;
    bool measured_valid = false;

    while (cycle < max_cycles && !halted) {
        dut->clk_i = 0;
        dut->instr_rvalid_i = (i_delay == 0);
        dut->instr_rdata_i  = i_data;
        dut->data_rvalid_i  = (d_delay == 0);
        dut->data_rdata_i   = d_data;
        dut->eval();

        dut->instr_gnt_i = dut->instr_req_o && (i_delay <= 0);
        dut->data_gnt_i  = dut->data_req_o  && (d_delay <= 0);
        dut->eval();
#ifdef TRACE
        if (tfp && counting) tfp->dump(2 * cycle * fst_hp);   // clock low
#endif

        if (i_delay > 0) i_delay--; else i_delay = -1;
        if (d_delay > 0) d_delay--; else d_delay = -1;

        if (dut->instr_req_o && dut->instr_gnt_i) {
            uint32_t a = dut->instr_addr_o;
            i_data = in_range(a) ? mem[a >> 2] : 0;
            int d = (int)iwait;
            if (ic_sets) {
                uint32_t line = a / ic_line, set = line % ic_sets, tag = line | 0x80000000u;
                if (ic_tag[set] == tag) { d = 0; if (counting) ic_hit++; }
                else { ic_tag[set] = tag; if (counting) ic_miss++; }
            }
            i_delay = d; if (counting) n_ifetch++;
            if (counting && last_ia_valid && a != last_ia + 4) redirs[a]++;
            last_ia = a; last_ia_valid = true;
        }

        if (dut->data_req_o && dut->data_gnt_i) {
            d_delay = (int)wait_states;
            uint32_t a  = dut->data_addr_o;
            uint32_t be = dut->data_be_o;
            if (dut->data_we_o) {
                if (a == MAGIC_HALT) {
                    halt_value = dut->data_wdata_o; halted = true;
                } else if (a == MAGIC_START) {
                    counting = true; count_start = cycle;
                } else if (a == MAGIC_AUX) {
                    printf("AUX %u\n", dut->data_wdata_o);
                } else if (a == MAGIC_STOP) {
                    if (counting) { measured = cycle - count_start;
                                    measured_valid = true; counting = false; }
                } else if (in_range(a)) {
                    if (counting) n_dwrite++;
                    uint32_t old = mem[a >> 2], wd = dut->data_wdata_o, m = 0;
                    for (int b = 0; b < 4; b++) if (be & (1u << b)) m |= 0xFFu << (b * 8);
                    mem[a >> 2] = (old & ~m) | (wd & m);
                }
                d_data = 0;
            } else {
                d_data = in_range(a) ? mem[a >> 2] : 0; if (counting) n_dread++;
            }
        }

#ifndef GATE
        if (counting) {   // registered event outputs, sampled where the CSR counter would add them
            auto* q = dut->rootp;
            ev[1] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_minstret_o;
            ev[2] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_ld_stall_o;
            ev[3] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_jr_stall_o;
            ev[4] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_imiss_o;
            ev[5] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_load_o;
            ev[6] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_store_o;
            ev[7] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_jump_o;
            ev[8] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_branch_o;
            ev[9] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_branch_taken_o;
            ev[10] += q->cv32e40p_core__DOT__id_stage_i__DOT__mhpmevent_compressed_o;
            if (q->cv32e40p_core__DOT__if_stage_i__DOT__branch_req) redirpcs[q->cv32e40p_core__DOT__if_stage_i__DOT__branch_addr_n & ~1u]++;
        }
#endif
        {   // debug: ring buffer of the last 64 issues (pc_id, cycle) and controller state
            auto* q = dut->rootp;
            static uint32_t rb_pc[64]; static uint64_t rb_c[64]; static int rb_n = 0; static uint64_t last_issue = 0;
            if (q->cv32e40p_core__DOT__id_valid && q->cv32e40p_core__DOT__is_decoding) {
                rb_pc[rb_n % 64] = q->cv32e40p_core__DOT__pc_id; rb_c[rb_n % 64] = cycle; rb_n++; last_issue = cycle;
                static bool shown2 = false;
                if (!shown2 && q->cv32e40p_core__DOT__pc_id == (uint32_t)q->cv32e40p_core__DOT__hwlp_end && (uint32_t)q->cv32e40p_core__DOT__hwlp_cnt != 0) {
                    shown2 = true; printf("first exit with count %u at cycle %llu; before it:\n", (uint32_t)q->cv32e40p_core__DOT__hwlp_cnt, (unsigned long long)cycle);
                    for (int k = rb_n - 8; k < rb_n; k++) if (k >= 0) printf("  %llu %08x\n", (unsigned long long)rb_c[k % 64], rb_pc[k % 64]);
                }
                static bool shown = false;
                if (!shown && cycle > 1000 && q->cv32e40p_core__DOT__pc_id == 0) {
                    shown = true; printf("first issue at 0 after start, cycle %llu; before it:\n", (unsigned long long)cycle);
                    for (int k = rb_n - 64; k < rb_n; k++) if (k >= 0) printf("  %llu %08x\n", (unsigned long long)rb_c[k % 64], rb_pc[k % 64]);
                    printf("  hwlp cnt0=%u start0=%08x end0=%08x\n", (uint32_t)q->cv32e40p_core__DOT__hwlp_cnt, (uint32_t)q->cv32e40p_core__DOT__hwlp_start, (uint32_t)q->cv32e40p_core__DOT__hwlp_end);
                }
            }
            if (cycle + 1 == max_cycles) {
                printf("last issue at cycle %llu; last issues:\n", (unsigned long long)last_issue);
                for (int k = rb_n - 40; k < rb_n; k++) if (k >= 0) printf("  %llu %08x\n", (unsigned long long)rb_c[k % 64], rb_pc[k % 64]);
                printf("state: pc_id=%08x pc_if=%08x instr_valid_id=%d ctrl_fsm=%d hwlp_cnt0=%u hwlp_start0=%08x hwlp_end0=%08x cnt1=%u end1=%08x instr_req=%d\n",
                    q->cv32e40p_core__DOT__pc_id, q->cv32e40p_core__DOT__pc_if,
                    q->cv32e40p_core__DOT__id_stage_i__DOT__instr_valid_i,
                    q->cv32e40p_core__DOT__id_stage_i__DOT__controller_i__DOT__ctrl_fsm_cs,
                    (uint32_t)(q->cv32e40p_core__DOT__hwlp_cnt), (uint32_t)(q->cv32e40p_core__DOT__hwlp_start), (uint32_t)(q->cv32e40p_core__DOT__hwlp_end),
                    (uint32_t)(q->cv32e40p_core__DOT__hwlp_cnt >> 32), (uint32_t)(q->cv32e40p_core__DOT__hwlp_end >> 32), dut->instr_req_o);
            }
        }
        dut->clk_i = 1;
        dut->eval();
#ifdef TRACE
        if (tfp && counting) tfp->dump((2 * cycle + 1) * fst_hp);   // clock high
#endif

        cycle++;
        if (cycle == 5)  dut->rst_ni = 1;
        if (cycle == 10) dut->fetch_enable_i = 1;
    }

    if (redirpc_file) { FILE* rf = fopen(redirpc_file, "w"); if (rf) { for (auto& kv : redirpcs) fprintf(rf, "%08x %llu\n", kv.first, (unsigned long long)kv.second); fclose(rf); } }
    if (redir_file) { FILE* rf = fopen(redir_file, "w"); if (rf) { for (auto& kv : redirs) fprintf(rf, "%08x %llu\n", kv.first, (unsigned long long)kv.second); fclose(rf); } }
#ifdef TRACE
    if (tfp) { tfp->close(); delete tfp; }
#endif
    dut->final();
    delete dut;

    if (halted) {
        printf("HALT at cycle %llu, value = %u (0x%08x)\n",
               (unsigned long long)cycle, halt_value, halt_value);
        if (measured_valid && ic_sets)
            printf("ICACHE size=%u line=%u hits=%llu misses=%llu\n", ic_size, ic_line,
                   (unsigned long long)ic_hit, (unsigned long long)ic_miss);
        if (measured_valid)
            printf("MEASURED %llu cycles (wait_states=%u iwait=%u) dread=%llu dwrite=%llu ifetch=%llu\n",
                   (unsigned long long)measured, wait_states, iwait, (unsigned long long)n_dread, (unsigned long long)n_dwrite, (unsigned long long)n_ifetch);
#ifndef GATE
        if (measured_valid) { printf("EVENTS"); for (int e = 1; e <= 10; e++) printf(" ev%d=%llu", e, (unsigned long long)ev[e]); printf("\n"); }
#endif
        return 0;
    }
    printf("TIMEOUT after %llu cycles\n", (unsigned long long)cycle);
    return 2;
}
