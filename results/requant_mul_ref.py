#!/usr/bin/env python3
"""Independent Python model of the multiplier-based requantisation modes (sw/requant.h REQUANT_MUL=1, 2;
review round R12) on the kernels' synthetic data: checksums for 3x3 and 5x5 depthwise and 1x1 pointwise.

  mode 1: (acc * 23 + 1024) >> 11, clamp to int8
  mode 2: ((acc * 1518500250) >> 36 + 1) >> 1, clamp to int8 (CMSIS-NN single rounding, Q31 0.7071, shift 6)

Usage: requant_mul_ref.py [--self-test]; imported by requant_mul_model.py."""
import sys

def _data(n_in, n_w, groups):
    st = [1]
    def rnd():
        st[0] = (st[0] * 1103515245 + 12345) & 0xFFFFFFFF
        return ((st[0] >> 16) & 0xFF) - 128
    return rnd

def rq(acc, mode):
    if mode == 0: v = acc >> 7                                    # the default power-of-two shift
    elif mode == 1: v = (acc * 23 + 1024) >> 11
    elif mode == 2: v = (((acc * 1518500250) >> 36) + 1) >> 1
    else: raise ValueError(mode)
    return max(-128, min(127, v))

def dw(CH, H, W, K, mode):
    rnd = _data(0, 0, 0); inp = []; wt = []
    for c in range(CH):
        inp.append([[rnd() >> 2 for x in range(W)] for y in range(H)])
        wt.append([[rnd() >> 3 for j in range(K)] for i in range(K)])
    tot = 0
    for c in range(CH):
        for oy in range(H - K + 1):
            for ox in range(W - K + 1):
                tot += rq(sum(inp[c][oy + i][ox + j] * wt[c][i][j] for i in range(K) for j in range(K)), mode)
    return tot & 0xFFFF

def pw(CI, CO, H, W, mode):
    rnd = _data(0, 0, 0); P = H * W
    inp = [[rnd() >> 2 for c in range(CI)] for p in range(P)]
    wt = [[rnd() >> 3 for c in range(CI)] for o in range(CO)]
    return sum(rq(sum(inp[p][c] * wt[o][c] for c in range(CI)), mode) for p in range(P) for o in range(CO)) & 0xFFFF

def reference(family, shape, mode):
    f = list(map(int, shape.split('x')))
    return pw(*f, mode) if family == 'pw' else dw(*f, 3 if family == 'dw3' else 5, mode)

if __name__ == '__main__':
    # the model reproduces the committed checksums of the default mode
    assert reference('dw3', '8x16x16', 0) == 64747
    print({m: {fam: reference(fam, s, m) for fam, s in (('dw3', '8x16x16'), ('dw5', '8x16x16'), ('pw', '16x16x8x8'))} for m in (0, 1, 2)})
