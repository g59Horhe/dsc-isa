/* Shared requantisation: arithmetic right shift by SHIFT, saturate to int8.
 *
 * Written as inline asm so that every kernel executes the identical
 * instruction sequence. GCC turns the C "branchless" XOR form back into
 * compare-and-branch, and the two taken branches per pixel it emits cost
 * more cycles than the operand-supply effect under study. A fast-path form
 * with a not-taken branch is not expressible in inline asm: the saturating
 * case has to live out of line, and the assembler then inverts the branch
 * into bnez+j, which is taken again.
 *
 * Nine instructions, no branch, data-independent. Result is the saturated
 * value: acc ^ ((acc ^ sat) & mask), with mask = -1 when out of range.
 *
 * REQUANT_ASM(acc, t, u): acc is in/out, t and u are scratch registers.
 *
 * -DREQUANT_CLIP=1 replaces the saturation with the Xpulp clip instruction
 * (cv.clip for int8, cv.clipu for 0..255 in REAL_DATA mode): two
 * instructions instead of nine or eight. COREV_PULP=1 only.
 */
#ifndef REQUANT_H
#define REQUANT_H
/* The Zbb-style form's max and min: Xpulp's cv.max / cv.min on CV32E40P, or with -DZBB_STD=1 the standard
 * Zbb max / min (opcode 0x33, funct7 0x05, funct3 110 / 100), for a core with Zbb such as Ibex built
 * with RV32B. Both are one-cycle R-type operations with 32-bit encodings. */
#if ZBB_STD
#define RQ_MAX ".insn r 0x33, 0x6, 0x05,"
#define RQ_MIN ".insn r 0x33, 0x4, 0x05,"
#else
#define RQ_MAX ".insn r 0x2b, 0x3, 0x2d,"
#define RQ_MIN ".insn r 0x2b, 0x3, 0x2b,"
#endif
#define RQ_XS(x) RQ_S(x)
#define RQ_S(x) #x

#ifdef REAL_DATA
#define RH_S(x) #x
#define RH_XS(x) RH_S(x)
#include RH_XS(REAL_HDR)   /* defines REAL_SHIFT, REAL_CHECKSUM, real_input[], real_weight[] */
/* Real-data mode (-DREAL_DATA=1 -include sw/real/<kernel>_<shape>.h): uint8
 * activations with zero point 0, int8 weights, shift REAL_SHIFT from the
 * layer's real multiplier, output = clamp(acc >> shift, 0, 255), which is
 * ReLU6 in the quantised domain. Eight instructions, no branch. */
typedef unsigned char act_t;
typedef unsigned char out_t;
#if REQUANT_MUL
#error "REQUANT_MUL is a synthetic-data measurement only"
#endif
#undef SHIFT
#define SHIFT REAL_SHIFT
#if REQUANT_TFL
/* Review round R15: TFLite's uint8 requantisation, bit-exact with its reference kernels (-DREAL_HDR=real/bx_*.h, which
 * defines real_bias[], BX_M0, BX_E and BX_ZP). out = clamp(RDBPOT(SRDHM(acc + bias, M0), E) + zp, 0, 255), where
 *   SRDHM(a, M0) = (a*M0 + nudge) / 2^31 truncated toward zero, nudge 2^30 or 1 - 2^30 by the product's sign, which
 *     equals floor((a*M0 + 2^30) / 2^31) for every sign (M0 > 0, so the saturating case never occurs): mul, mulh,
 *     a 64-bit add of 2^30 with carry, and the 64-bit shift by 31;
 *   RDBPOT(x, E) = (x >> E) + (rem > thr), rem = x & (2^E - 1), thr = (2^E - 1) / 2 + (x < 0): round half away from 0.
 * Assembly kernels take the channel's bias from tp (RQ_CHANNEL sets it, a volatile asm at the top of each channel);
 * C call sites add it in C (RQ_B) and use REQUANT_ASM_NB, so no non-volatile asm depends on tp.
 * M0 is loaded with lui/addi in the sequence (no register to spare in the asm blocks). Clamp: the default branch-free
 * 0..255 clamp, or cv.clipu with -DREQUANT_CLIP=1. */
#if BX_ZP != 0
#error "the bit-exact layer's output zero point is 0; a nonzero one needs an addi"
#endif
#define RQ_TFL_SRDHM(acc, t, u) \
  "lui " t ",%%hi(" RQ_XS(BX_M0) ")\n addi " t "," t ",%%lo(" RQ_XS(BX_M0) ")\n" \
  "mulh " u "," acc "," t "\n mul " acc "," acc "," t "\n" \
  "lui " t ",0x40000\n add " acc "," acc "," t "\n sltu " t "," acc "," t "\n add " u "," u "," t "\n" \
  "slli " u "," u ",1\n srli " acc "," acc ",31\n or " acc "," acc "," u "\n"
#define RQ_TFL_RDBPOT(acc, t, u) \
  "andi " t "," acc "," RQ_XS(((1 << BX_E) - 1)) "\n srli " u "," acc ",31\n addi " u "," u "," RQ_XS((((1 << BX_E) - 1) >> 1)) "\n" \
  "slt " u "," u "," t "\n srai " acc "," acc "," RQ_XS(BX_E) "\n add " acc "," acc "," u "\n"
#if REQUANT_CLIP && RQ_FUSE
/* Review round R17: RoundingDivideByPOT as Xpulp's cv.addRN acc,acc,x0,E (round half up; opcode 0x5b, funct3 010,
 * funct7 = 0b10:E). For x >= 0 it equals RDBPOT's round half away from zero; for x < 0 both are <= 0 and the clamp
 * below makes both 0, so the output stays bit-exact. x + 2^(E-1) cannot overflow: for every int32 acc + bias,
 * x <= ((2^31 - 1) * M0 + 2^30) / 2^31 < M0 + 1, and M0 + 2^(E-1) < 2^31 is asserted below. Clip cells only. */
#if BX_E < 1 || BX_E > 31 || BX_M0 + (1 << (BX_E - 1)) >= 2147483647
#error "the fused bit-exact form needs 1 <= E <= 31 and M0 + 2^(E-1) < 2^31 - 1 (no overflow in cv.addRN's rounding add)"
#endif
#define RQ_TFL_CORE(acc, t, u) RQ_TFL_SRDHM(acc, t, u) ".insn r 0x5b, 0x2, " RQ_XS((0x40 | BX_E)) ", " acc ", " acc ", x0\n"
#else
#define RQ_TFL_CORE(acc, t, u) RQ_TFL_SRDHM(acc, t, u) RQ_TFL_RDBPOT(acc, t, u)
#endif
#if REQUANT_CLIP && RQ_FUSE
#define RQ_TFL_CLAMP(acc, t) ".insn r 0x2b, 0x3, 0x39, " acc ", " acc ", x9\n"
#define RQ_N 14   /* bias add + 11 + cv.addRN + cv.clipu */
#elif REQUANT_CLIP
#define RQ_TFL_CLAMP(acc, t) ".insn r 0x2b, 0x3, 0x39, " acc ", " acc ", x9\n"
#define RQ_N 19   /* bias add + 17 + cv.clipu */
#else
#define RQ_TFL_CLAMP(acc, t) \
  "srai " t "," acc ",31\n xori " t "," t ",-1\n and " acc "," acc "," t "\n" \
  "sltiu " t "," acc ",256\n addi " t "," t ",-1\n or " acc "," acc "," t "\n andi " acc "," acc ",255\n"
#define RQ_N 25   /* bias add + 17 + 7 */
#endif
#define REQUANT_ASM(acc, t, u) "add " acc "," acc ",tp\n" RQ_TFL_CORE(acc, t, u) RQ_TFL_CLAMP(acc, t)
#define REQUANT_ASM_NB(acc, t, u) RQ_TFL_CORE(acc, t, u) RQ_TFL_CLAMP(acc, t)
#define RQ_CHANNEL(c) asm volatile ("mv tp,%0" : : "r"(real_bias[c]))
#define RQ_B(acc, c) ((acc) + real_bias[c])
#elif REQUANT_CLIP
/* Xpulp cv.clipu rD, rs1, Is2: rD = clamp(rs1, 0, 2^(Is2-1)-1); Is2 = 9 -> 0..255.
 * R-type, opcode 0x2b, funct3 011, funct7 0x39, Is2 in the rs2 field (x9). */
#define RQ_N 2
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  ".insn r 0x2b, 0x3, 0x39, " acc ", " acc ", x9\n"
#elif REQUANT_ZBB
/* Zbb-style clamp with real min and max: srai; cv.max acc,acc,x0; cv.min acc,acc,tp. CV32E40P has
 * no Zbb; Xpulp's general-ALU cv.max and cv.min (opcode 0x2b, funct3 011, funct7 0x2d and 0x2b) are
 * the same one-cycle comparator operation with 32-bit encodings, as Zbb's max and min are (neither
 * has a compressed form). COREV_PULP=1 only. The bound 255 is in tp, set once by sw/crt0.S: GCC
 * never allocates tp, so it costs neither a register nor an asm operand. */
#define RQ_N 3
#define REQUANT_ASM_LH(acc, lo, hi) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  RQ_MAX " " acc ", " acc ", " lo "\n" \
  RQ_MIN " " acc ", " acc ", " hi "\n"
#define REQUANT_ASM(acc, t, u) REQUANT_ASM_LH(acc, "x0", "tp")
#elif REQUANT_BRANCH
/* Review measurement (2026-10-30): fast path with a not-taken branch; the slow path lives in GAS
 * subsection 1 of .text, so it is laid out after the loop without a jump on the common path.
 * Common path: srai; sltiu; beqz = 3 instructions. Not usable inside hardware-loop bodies. */
#define RQ_N 3
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  "sltiu " t "," acc ",256\n" \
  "beqz " t ",7f\n" \
  ".subsection 1\n" \
  "7: slt " u "," acc ",x0\n" \
  "addi " u "," u ",-1\n" \
  "andi " acc "," u ",255\n" \
  "j 8f\n" \
  ".subsection 0\n" \
  "8:\n"
#else
#define RQ_N 8   /* instructions in REQUANT_ASM; hardware-loop body lengths use it */
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  "srai " t "," acc ",31\n" \
  "xori " t "," t ",-1\n" \
  "and " acc "," acc "," t "\n" \
  "sltiu " t "," acc ",256\n" \
  "addi " t "," t ",-1\n" \
  "or " acc "," acc "," t "\n" \
  "andi " acc "," acc ",255\n"
#endif /* REQUANT_CLIP */
#else
typedef signed char act_t;
typedef signed char out_t;
#ifndef SHIFT
#define SHIFT 7
#endif
#if REQUANT_MUL
/* Review measurement (2026-12-04, R12): requantisation with a real multiplier in place of the
 * power-of-two shift. The multiplier lives in tp, set once by sw/crt0.S (GCC never allocates tp), so
 * no kernel gains an asm operand. Synthetic data only. Saturation as in the default form (8
 * instructions after the shift), or cv.clip with -DREQUANT_CLIP=1.
 *   REQUANT_MUL=1, multiply-add-shift: (acc * 23 + 1024) >> 11, i.e. a scale of about 1/89 with
 *     round-half-up (mul, addi, srai; mul is one cycle on CV32E40P).
 *   REQUANT_MUL=2, high multiply with single rounding, as CMSIS-NN's requantize: Q31 multiplier
 *     1518500250 (0.7071) and right shift 6, ((acc * M) >> 36 + 1) >> 1 computed exactly as
 *     ((mulh(acc, M) >> 4) + 1) >> 1 (mulh, srai, addi, srai; mulh is five cycles).
 * With -DREQUANT_CLIP=1 -DRQ_FUSE=1 the final add-and-shift becomes Xpulp's cv.addRN
 * (rD = (rs1 + rs2 + 2^(Is3-1)) >>> Is3: opcode 0x5b, funct3 010, bits 31:30 = 10, Is3 in 29:25),
 * the same arithmetic in one instruction. */
#if REQUANT_MUL == 1
#define RQ_MUL_TP 23
#define RQ_PRE(acc) "mul " acc "," acc ",tp\n addi " acc "," acc ",1024\n srai " acc "," acc ",11\n"
#define RQ_N_SAT 11   /* mul, addi, srai + 8 */
#define RQ_N_CLIP 4
#define RQ_FUSED(acc) "mul " acc "," acc ",tp\n .insn r 0x5b, 0x2, 0x4b, " acc ", " acc ", x0\n"   /* cv.addRN acc,acc,x0,11 */
#elif REQUANT_MUL == 2
#define RQ_MUL_TP 1518500250
#define RQ_PRE(acc) "mulh " acc "," acc ",tp\n srai " acc "," acc ",4\n addi " acc "," acc ",1\n srai " acc "," acc ",1\n"
#define RQ_N_SAT 12   /* mulh, srai, addi, srai + 8 */
#define RQ_N_CLIP 5
#define RQ_FUSED(acc) "mulh " acc "," acc ",tp\n .insn r 0x5b, 0x2, 0x45, " acc ", " acc ", x0\n"  /* cv.addRN acc,acc,x0,5 */
#else
#error "REQUANT_MUL must be 1 or 2"
#endif
#if REQUANT_CLIP && RQ_FUSE
#define RQ_N 3
#define REQUANT_ASM(acc, t, u) RQ_FUSED(acc) ".insn r 0x2b, 0x3, 0x38, " acc ", " acc ", x8\n"
#elif REQUANT_CLIP
#define RQ_N RQ_N_CLIP
#define REQUANT_ASM(acc, t, u) RQ_PRE(acc) ".insn r 0x2b, 0x3, 0x38, " acc ", " acc ", x8\n"
#else
#define RQ_N RQ_N_SAT
#define REQUANT_ASM(acc, t, u) \
  RQ_PRE(acc) \
  "addi " t "," acc ",128\n" \
  "sltiu " t "," t ",256\n" \
  "addi " t "," t ",-1\n" \
  "srai " u "," acc ",31\n" \
  "xori " u "," u ",127\n" \
  "xor " u "," u "," acc "\n" \
  "and " u "," u "," t "\n" \
  "xor " acc "," acc "," u "\n"
#endif
#elif REQUANT_CLIP
/* Xpulp cv.clip rD, rs1, Is2: rD = clamp(rs1, -2^(Is2-1), 2^(Is2-1)-1); Is2 = 8 -> int8.
 * R-type, opcode 0x2b, funct3 011, funct7 0x38, Is2 in the rs2 field (x8). */
#define RQ_N 2
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  ".insn r 0x2b, 0x3, 0x38, " acc ", " acc ", x8\n"
#elif REQUANT_ZBB
/* Zbb-style clamp with real min and max: srai; cv.max acc,acc,tp; cv.min acc,acc,u (see the REAL_DATA
 * form above for the encodings). The lower bound -128 is in tp, set once by sw/crt0.S; the upper
 * bound 127 lives in u, the scratch register this form does not otherwise need, loaded by RQ_INIT
 * once at the top of each asm block (once per output row). requant() takes it as an asm input. */
#define RQ_N 3
#define REQUANT_ASM_LH(acc, lo, hi) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  RQ_MAX " " acc ", " acc ", " lo "\n" \
  RQ_MIN " " acc ", " acc ", " hi "\n"
#define REQUANT_ASM(acc, t, u) REQUANT_ASM_LH(acc, "tp", u)
#define RQ_INIT(u) "li " u ",127\n"
#elif REQUANT_BRANCH
/* Review measurement (2026-10-30): fast path with a not-taken branch, slow path in GAS subsection 1
 * (laid out after the loop, no jump on the common path). Common path: srai; addi; sltiu; beqz =
 * 4 instructions (3 with the two bounds preloaded in registers). Not usable in hardware-loop bodies. */
#define RQ_N 4
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  "addi " t "," acc ",128\n" \
  "sltiu " t "," t ",256\n" \
  "beqz " t ",7f\n" \
  ".subsection 1\n" \
  "7: srai " u "," acc ",31\n" \
  "xori " acc "," u ",127\n" \
  "j 8f\n" \
  ".subsection 0\n" \
  "8:\n"
#else
#define RQ_N 9   /* instructions in REQUANT_ASM; hardware-loop body lengths use it */
#define REQUANT_ASM(acc, t, u) \
  "srai " acc "," acc "," RQ_XS(SHIFT) "\n" \
  "addi " t "," acc ",128\n" \
  "sltiu " t "," t ",256\n" \
  "addi " t "," t ",-1\n" \
  "srai " u "," acc ",31\n" \
  "xori " u "," u ",127\n" \
  "xor " u "," u "," acc "\n" \
  "and " u "," u "," t "\n" \
  "xor " acc "," acc "," u "\n"
#endif /* REQUANT_CLIP */
#endif /* REAL_DATA */

/* RQ_INIT(u): set-up a saturation form needs at the top of every asm block that contains
 * REQUANT_ASM (the Zbb form's bounds); empty for every other form. */
#ifndef RQ_INIT
#define RQ_INIT(u) ""
#endif
/* RQ_CHANNEL(c): per-channel set-up at the top of each channel loop of an assembly kernel (the bit-exact mode's bias
 * in tp); RQ_B(acc, c): what a C call site adds before requant() (its bias); REQUANT_ASM_NB: requant()'s sequence.
 * All empty or the identity outside REQUANT_TFL, so every other build is unchanged. */
#ifndef RQ_CHANNEL
#define RQ_CHANNEL(c) do {} while (0)
#endif
#ifndef RQ_B
#define RQ_B(acc, c) (acc)
#endif
#ifndef REQUANT_ASM_NB
#define REQUANT_ASM_NB REQUANT_ASM
#endif

static inline out_t requant(int acc) {
    int t, u;
#if REQUANT_ZBB && !REQUANT_CLIP && defined(REAL_DATA)
    asm (REQUANT_ASM("%0", "%1", "%2") : "+r"(acc));
    (void)t; (void)u;
#elif REQUANT_ZBB && !REQUANT_CLIP
    asm (REQUANT_ASM_LH("%0", "tp", "%[hi]") : "+r"(acc) : [hi]"r"(127));
    (void)t; (void)u;
#else
    asm (REQUANT_ASM_NB("%0", "%1", "%2") : "+r"(acc), "=&r"(t), "=&r"(u));
#endif
    return (out_t)acc;
}
#endif
