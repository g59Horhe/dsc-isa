/* int8 depthwise 3x3 -- cv.dotsp.b, two outputs per row word, hand-written inner loop.
 *
 * Review round R13: the formulation of PULP-NN's pulp_nn_depthwise_3x3_s1 (two adjacent outputs from the same
 * three row words, the second against the coefficient vector shifted by one byte), written as a hand kernel with
 * the arithmetic, data, checksum and requantisation (requant.h) of the other 3x3 kernels.
 * Output x uses the word of bytes x..x+3 of each kernel row with [k0 k1 k2 0], output x+1 the same word with
 * [0 k0 k1 k2]: three word loads and six dot products per output pair, no add (the dot products accumulate).
 *
 * PAIR_MERGE=0 (default): one pair per iteration, the pointer advancing two bytes, so every other pair's three
 *   loads are at an address 2 mod 4 (misaligned word loads, one extra bus access each).
 * PAIR_MERGE=1: two pairs per iteration from aligned words only. The first pair uses the row words at x (kept from
 *   the previous iteration); the second the word of bytes x+2..x+5, merged from the words at x and x+4 with two
 *   shifts and an or (RV32I). No misaligned loads. Needs OW = 2 mod 4 (W = 0 mod 4): the last pair of a row uses
 *   the words already loaded.
 *
 * XPULP_CTRL=0: RV32IMC control, one base pointer, addi + bne per iteration.
 * XPULP_CTRL=1: hardware loop over the row, post-increment loads and stores.
 */
#include "bench.h"
#include "requant.h"
#include "xpulp.h"
#ifndef XPULP_CTRL
#define XPULP_CTRL 0
#endif
#ifndef PAIR_MERGE
#define PAIR_MERGE 0
#endif
#ifndef DW_OUT_PTR
#define DW_OUT_PTR(ch) (&output[ch][0][0])   /* block.c redirects this into the pointwise input */
#endif
#ifndef OSTRIDE
#define OSTRIDE 1
#endif
#ifndef CH
#define CH 8
#endif
#ifndef H
#define H 16
#endif
#ifndef W
#define W 16
#endif
#define K 3
#define OH (H - K + 1)
#define OW (W - K + 1)
#if OW % 2 != 0
#error "the pair formulation needs an even output width"
#endif
#if PAIR_MERGE && (W % 4 != 0)
#error "PAIR_MERGE needs W = 0 mod 4"
#endif
#define XS(x) S_(x)
#define S_(x) #x

static act_t input[CH][H][W] __attribute__((aligned(4)));
static signed char weight[CH][K][K];
static out_t output[CH][OH][OW];

static unsigned int rng_state;
static int rnd(void) { rng_state = rng_state * 1103515245u + 12345u; return (int)((rng_state >> 16) & 0xFF) - 128; }
#ifdef REAL_DATA
#include "real_init.h"
REAL_INIT(input, CH*H*W, weight, CH*K*K)
#else
static void init_data(void) {
    rng_state = 1;
    for (int c = 0; c < CH; c++) {
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) input[c][y][x] = (signed char)(rnd() >> 2);
        for (int i = 0; i < K; i++) for (int j = 0; j < K; j++) weight[c][i][j] = (signed char)(rnd() >> 3);
    }
}
#endif
static inline unsigned int pack3(int a, int b, int c) {
    return ((unsigned)(a & 0xFF)) | ((unsigned)(b & 0xFF) << 8) | ((unsigned)(c & 0xFF) << 16);
}
/* one output pair from row words a, b, c: s0 with [k0 k1 k2 0], s1 with [0 k0 k1 k2] */
#define PAIR(s0, s1, a, b, c) \
  DOTSP(s0, a, "%[w0]") DOTSP(s1, a, "%[v0]") SDOTSP(s0, b, "%[w1]") SDOTSP(s1, b, "%[v1]") SDOTSP(s0, c, "%[w2]") SDOTSP(s1, c, "%[v2]")
/* the word of bytes x+2..x+5 from the words at x (lo) and x+4 (hi), into m */
#define MERGE(m, lo, hi) "srli " m "," lo ",16\n slli %[t]," hi ",16\n or " m "," m ",%[t]\n"
#define RQ2(s0, s1) REQUANT_ASM(s0, "%[t]", "%[u]") REQUANT_ASM(s1, "%[t]", "%[u]")

static void dwconv_simd_pair_asm(void) {
    for (int ch = 0; ch < CH; ch++) {
        RQ_CHANNEL(ch);   /* the bit-exact mode's bias in tp; nothing otherwise */
        const signed char *wp = &weight[ch][0][0];
        const unsigned int w0 = pack3(wp[0], wp[1], wp[2]), w1 = pack3(wp[3], wp[4], wp[5]), w2 = pack3(wp[6], wp[7], wp[8]);
        const unsigned int v0 = w0 << 8, v1 = w1 << 8, v2 = w2 << 8;
        out_t *op = DW_OUT_PTR(ch);
        for (int oy = 0; oy < OH; oy++) {
            const act_t *p = &input[ch][oy][0];
            int s0, s1, t, u;
#if !PAIR_MERGE
            unsigned int a, b, c;
#if XPULP_CTRL
            int cnt = OW / 2;
            asm volatile (
              RQ_INIT("%[u]")
              XPULP_ASM_BEGIN
              HWLOOP0("%[cnt]", RQ_XS(12+2*RQ_N))   /* 3 loads + 6 dot products + 2 x requant + 2 stores, + 1 */
              LW_INC("%[a]", "%[p]", "2")
              "lw %[b]," XS(W-2) "(%[p])\n lw %[c]," XS(2*W-2) "(%[p])\n"
              PAIR("%[s0]", "%[s1]", "%[a]", "%[b]", "%[c]")
              RQ2("%[s0]", "%[s1]")
              SB_INC("%[s0]", "%[op]", XS(OSTRIDE)) SB_INC("%[s1]", "%[op]", XS(OSTRIDE))
              XPULP_ASM_END
              : [p]"+r"(p), [op]"+r"(op), [a]"=&r"(a), [b]"=&r"(b), [c]"=&r"(c), [s0]"=&r"(s0), [s1]"=&r"(s1), [t]"=&r"(t), [u]"=&r"(u)
              : [cnt]"r"(cnt), [w0]"r"(w0), [w1]"r"(w1), [w2]"r"(w2), [v0]"r"(v0), [v1]"r"(v1), [v2]"r"(v2)
              : "memory");
#else
            const act_t *pend = p + OW;
            asm volatile (
              RQ_INIT("%[u]")
              "1:\n"
              "lw %[a],0(%[p])\n lw %[b]," XS(W) "(%[p])\n lw %[c]," XS(2*W) "(%[p])\n"
              PAIR("%[s0]", "%[s1]", "%[a]", "%[b]", "%[c]")
              RQ2("%[s0]", "%[s1]")
              "sb %[s0],0(%[op])\n sb %[s1]," XS(OSTRIDE) "(%[op])\n addi %[p],%[p],2\n addi %[op],%[op]," XS(2*OSTRIDE) "\n bne %[p],%[pend],1b\n"
              : [p]"+r"(p), [op]"+r"(op), [a]"=&r"(a), [b]"=&r"(b), [c]"=&r"(c), [s0]"=&r"(s0), [s1]"=&r"(s1), [t]"=&r"(t), [u]"=&r"(u)
              : [pend]"r"(pend), [w0]"r"(w0), [w1]"r"(w1), [w2]"r"(w2), [v0]"r"(v0), [v1]"r"(v1), [v2]"r"(v2)
              : "memory");
#endif
#else   /* PAIR_MERGE */
            unsigned int a0, b0, c0, a1, b1, c1, m; int s2, s3;
#if XPULP_CTRL
            int cnt = (OW - 2) / 4;
            p += 4;   /* p points one word ahead: the loop's post-increment load fetches the words at x+4 */
            asm volatile (
              RQ_INIT("%[u]")
              "lw %[a0],-4(%[p])\n lw %[b0]," XS(W-4) "(%[p])\n lw %[c0]," XS(2*W-4) "(%[p])\n"
              XPULP_ASM_BEGIN
              HWLOOP0("%[cnt]", RQ_XS(32+4*RQ_N))   /* 3 loads + 12 dot products + 9 merge + 4 x requant + 4 stores + 3 mv, + 1 */
              LW_INC("%[a1]", "%[p]", "4")
              "lw %[b1]," XS(W-4) "(%[p])\n lw %[c1]," XS(2*W-4) "(%[p])\n"
              PAIR("%[s0]", "%[s1]", "%[a0]", "%[b0]", "%[c0]")
              MERGE("%[m]", "%[a0]", "%[a1]") DOTSP("%[s2]", "%[m]", "%[w0]") DOTSP("%[s3]", "%[m]", "%[v0]")
              MERGE("%[m]", "%[b0]", "%[b1]") SDOTSP("%[s2]", "%[m]", "%[w1]") SDOTSP("%[s3]", "%[m]", "%[v1]")
              MERGE("%[m]", "%[c0]", "%[c1]") SDOTSP("%[s2]", "%[m]", "%[w2]") SDOTSP("%[s3]", "%[m]", "%[v2]")
              RQ2("%[s0]", "%[s1]") RQ2("%[s2]", "%[s3]")
              SB_INC("%[s0]", "%[op]", XS(OSTRIDE)) SB_INC("%[s1]", "%[op]", XS(OSTRIDE)) SB_INC("%[s2]", "%[op]", XS(OSTRIDE)) SB_INC("%[s3]", "%[op]", XS(OSTRIDE))
              "mv %[a0],%[a1]\n mv %[b0],%[b1]\n mv %[c0],%[c1]\n"
              XPULP_ASM_END
              PAIR("%[s0]", "%[s1]", "%[a0]", "%[b0]", "%[c0]")   /* the row's last pair, from the words already loaded */
              RQ2("%[s0]", "%[s1]")
              SB_INC("%[s0]", "%[op]", XS(OSTRIDE)) SB_INC("%[s1]", "%[op]", XS(OSTRIDE))
              : [p]"+r"(p), [op]"+r"(op), [a0]"=&r"(a0), [b0]"=&r"(b0), [c0]"=&r"(c0), [a1]"=&r"(a1), [b1]"=&r"(b1), [c1]"=&r"(c1), [m]"=&r"(m),
                [s0]"=&r"(s0), [s1]"=&r"(s1), [s2]"=&r"(s2), [s3]"=&r"(s3), [t]"=&r"(t), [u]"=&r"(u)
              : [cnt]"r"(cnt), [w0]"r"(w0), [w1]"r"(w1), [w2]"r"(w2), [v0]"r"(v0), [v1]"r"(v1), [v2]"r"(v2)
              : "memory");
#else
            const act_t *pend = p + OW - 2;
            asm volatile (
              RQ_INIT("%[u]")
              "lw %[a0],0(%[p])\n lw %[b0]," XS(W) "(%[p])\n lw %[c0]," XS(2*W) "(%[p])\n"
              "1:\n"
              "lw %[a1],4(%[p])\n lw %[b1]," XS(W+4) "(%[p])\n lw %[c1]," XS(2*W+4) "(%[p])\n"
              PAIR("%[s0]", "%[s1]", "%[a0]", "%[b0]", "%[c0]")
              MERGE("%[m]", "%[a0]", "%[a1]") DOTSP("%[s2]", "%[m]", "%[w0]") DOTSP("%[s3]", "%[m]", "%[v0]")
              MERGE("%[m]", "%[b0]", "%[b1]") SDOTSP("%[s2]", "%[m]", "%[w1]") SDOTSP("%[s3]", "%[m]", "%[v1]")
              MERGE("%[m]", "%[c0]", "%[c1]") SDOTSP("%[s2]", "%[m]", "%[w2]") SDOTSP("%[s3]", "%[m]", "%[v2]")
              RQ2("%[s0]", "%[s1]") RQ2("%[s2]", "%[s3]")
              "sb %[s0],0(%[op])\n sb %[s1]," XS(OSTRIDE) "(%[op])\n sb %[s2]," XS(2*OSTRIDE) "(%[op])\n sb %[s3]," XS(3*OSTRIDE) "(%[op])\n"
              "mv %[a0],%[a1]\n mv %[b0],%[b1]\n mv %[c0],%[c1]\n"
              "addi %[p],%[p],4\n addi %[op],%[op]," XS(4*OSTRIDE) "\n bne %[p],%[pend],1b\n"
              PAIR("%[s0]", "%[s1]", "%[a0]", "%[b0]", "%[c0]")
              RQ2("%[s0]", "%[s1]")
              "sb %[s0],0(%[op])\n sb %[s1]," XS(OSTRIDE) "(%[op])\n addi %[op],%[op]," XS(2*OSTRIDE) "\n"
              : [p]"+r"(p), [op]"+r"(op), [a0]"=&r"(a0), [b0]"=&r"(b0), [c0]"=&r"(c0), [a1]"=&r"(a1), [b1]"=&r"(b1), [c1]"=&r"(c1), [m]"=&r"(m),
                [s0]"=&r"(s0), [s1]"=&r"(s1), [s2]"=&r"(s2), [s3]"=&r"(s3), [t]"=&r"(t), [u]"=&r"(u)
              : [pend]"r"(pend), [w0]"r"(w0), [w1]"r"(w1), [w2]"r"(w2), [v0]"r"(v0), [v1]"r"(v1), [v2]"r"(v2)
              : "memory");
#endif
#endif
        }
    }
}

#ifndef NO_MAIN
int main(void) {
    BENCH_PAD();
    init_data();
    CYC_START(); dwconv_simd_pair_asm(); CYC_STOP();
    int sum = 0;
    for (int c = 0; c < CH; c++) for (int y = 0; y < OH; y++) for (int x = 0; x < OW; x++) sum += output[c][y][x];
#ifdef BX_N   /* bit-exact mode (review round R15): report the outputs that differ from TFLite's reference kernels */
    { int bad = 0; const unsigned char *o_ = (const unsigned char *)output; for (int i = 0; i < BX_N; i++) bad += o_[i] != bx_ref[i]; *(volatile int *)0x1000000C = bad; }
#endif
    return sum & 0xFFFF;
}
#endif
