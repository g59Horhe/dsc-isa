// Random-timing simulation of fv_top.sv / fv_nest.sv (the netlist of the formal check,
// FORMAL undefined). Every valid layout and loop count is run; instruction kinds are
// enumerated when there are at most 12 kind bits, otherwise KSAMP random kind vectors per
// layout and count. Each program runs once with zero-wait memory and SEEDS times with
// random grant/response sequences on both ports (and, if built with IRQ or DBG, random
// interrupt and debug requests). A run fails on a wrong decode PC, a hang (END not issued
// within LIMIT cycles) or more than 4 requests outstanding on a port.
// Build: build.sh / build_nest.sh.  usage: Vfv_top SEEDS LIMIT
#ifdef NEST
#include "Vfv_nest.h"
typedef Vfv_nest Top;
#define CNT1MAX 4
#else
#include "Vfv_top.h"
typedef Vfv_top Top;
#define CNT1MAX 1
#endif
#include "verilated.h"
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
#define KBITS (KWV * NN)
#define KSAMP 256
int main(int argc, char **argv) {
  int seeds = argc > 1 ? atoi(argv[1]) : 20, limit = argc > 2 ? atoi(argv[2]) : 50000;
  VerilatedContext ctx;
  long runs = 0, progs = 0, fails = 0, maxcyc = 0, nirq = 0, ndbg = 0;
  Top *probe = new Top(&ctx);
  std::mt19937 krng(12345);
  for (unsigned cnt1 = 1; cnt1 <= CNT1MAX; cnt1++)
  for (unsigned cnt = 1; cnt <= 7; cnt++)
    for (unsigned sz = 0; sz < (1u << NN); sz++) {
      probe->sim_sz = sz; probe->sim_kind = 0; probe->sim_cnt = cnt;
#ifdef NEST
      probe->sim_cnt1 = cnt1;
#endif
      probe->eval();
      if (!probe->sim_valid) continue;   // validity does not depend on kinds
      std::vector<unsigned> kinds;
      if (KBITS <= 12) for (unsigned k = 0; k < (1u << KBITS); k++) kinds.push_back(k);
      else for (int i = 0; i < KSAMP; i++) kinds.push_back(krng() & ((1u << KBITS) - 1));
      for (unsigned kind : kinds) {
        progs++;
        for (int seed = -1; seed < seeds; seed++) {
          Top *m = new Top(&ctx);
          m->sim_sz = sz; m->sim_kind = kind; m->sim_cnt = cnt;
#ifdef NEST
          m->sim_cnt1 = cnt1;
#endif
          std::mt19937 rng(seed * 7919 + sz * 131 + kind * 17 + cnt * 3 + cnt1);
          // per-run probabilities, so some runs are mostly fast and some mostly slow
          auto prob = [&](double lo) { return seed < 0 ? 1.0 : lo + (1 - lo) * (rng() % 1000) / 1000.0; };
          double pg = prob(0.15), pr = prob(0.15), pdg = prob(0.15), pdr = prob(0.15);
          double pi = seed < 0 ? 0.0 : 0.3 * (rng() % 1000) / 1000.0;
          double pd = seed < 0 ? 0.0 : 0.1 * (rng() % 1000) / 1000.0;
          std::uniform_real_distribution<double> u(0, 1);
          const char *why = nullptr; int c;
          for (c = 0; c < limit; c++) {
            m->sim_g = u(rng) < pg; m->sim_r = u(rng) < pr;
            m->sim_dg = u(rng) < pdg; m->sim_dr = u(rng) < pdr;
            m->sim_irq = u(rng) < pi; m->sim_dbg = u(rng) < pd;
            m->clk = 0; m->eval();
            if (m->sim_bad) { why = "wrong PC"; break; }
            if (m->sim_qn > 4) { why = "more than 4 outstanding"; break; }
            nirq += m->sim_irq_body; ndbg += m->sim_dbg_body;
            if (m->sim_done) break;
            m->clk = 1; m->eval();
          }
          if (!why && !m->sim_done) why = "hang";
          runs++;
          if (c > maxcyc && !why) maxcyc = c;
          if (why) {
            fails++;
            if (fails <= 5) printf("FAIL %s: sz=%x kind=%x cnt=%u cnt1=%u seed=%d cycle=%d\n", why, sz, kind, cnt, cnt1, seed, c);
          }
          delete m;
        }
      }
    }
  printf("%s N=%d KW=%d RELAX=%d IRQ=%d DBG=%d: %ld programs, %ld runs, %ld failing, longest passing run %ld cycles, "
         "handler entries inside the body: %ld mret, %ld dret\n",
#ifdef NEST
         "nest",
#else
         "single",
#endif
         NN, KWV, RELAXV, IRQV, DBGV, progs, runs, fails, maxcyc, nirq, ndbg);
  return fails ? 1 : 0;
}
