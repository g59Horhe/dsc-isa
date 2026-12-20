#!/usr/bin/env python3
"""Build a kernel with compressed instructions allowed inside its hardware-loop bodies.

Works on GCC's assembly output, so kernel sources stay unchanged. For every
cv.setup on loop 0 (`.insn i 0x2b, 0x4, x14, rs1, words`):
  - `.option rvc` after the setup, `.option norvc` before the last two body
    instructions, so those two stay 32-bit at lpend-8 and lpend-4 (the RTL's
    end detection compares pc_id+8 and pc_id+4 with lpend);
  - assemble, read the real body end from the disassembly, and rewrite the
    immediate; if the body is 2 mod 4 bytes long, keep its last compressible
    instruction 32-bit and rebuild.
The instruction count of every body is checked against the original.

Usage: rvcbody.py OUT_PREFIX SRC "CFLAGS"  (paths relative to the repo root)
Writes OUT_PREFIX.{s,elf,bin,hex} and prints one line per loop.
"""
import re, subprocess, sys, os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
GCC, OBJDUMP, OBJCOPY = "riscv32-unknown-elf-gcc", "riscv32-unknown-elf-objdump", "riscv32-unknown-elf-objcopy"
SETUP = re.compile(r"^(\s*\.insn\s+i\s+0x2b,\s*0x4,\s*x14,\s*\w+,\s*)(.+?)\s*$")


def is_instr(line):
    s = line.split("#")[0].strip()
    return bool(s) and (s.startswith(".insn") or not s.startswith(".")) and not s.endswith(":")


def body_lines(lines, i, n):
    """Indices of the n instruction lines after line i."""
    out, j = [], i + 1
    while len(out) < n:
        if is_instr(lines[j]):
            out.append(j)
        j += 1
    return out


def disasm(elf):
    txt = subprocess.run([OBJDUMP, "-d", elf], capture_output=True, text=True, check=True).stdout
    ins = []
    for l in txt.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)", l)
        if m:
            ins.append((int(m[1], 16), len(m[2]) // 2))
    return ins


def setups(ins, elf):
    """Addresses of loop-0 cv.setup instructions, in order."""
    raw = subprocess.run([OBJDUMP, "-d", elf], capture_output=True, text=True, check=True).stdout
    out = []
    for l in raw.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+([0-9a-f]{8})\s", l)
        if m:
            w = int(m[2], 16)
            if w & 0x7f == 0x2b and (w >> 12) & 7 == 4 and (w >> 8) & 0xf in (6, 7) and not (w >> 7) & 1:
                out.append(int(m[1], 16))
    return out


def build(prefix, lines, cflags):
    open(prefix + ".s", "w").write("\n".join(lines) + "\n")
    cmd = [GCC, "-I", f"{REPO}/sw", "-march=rv32imc", "-mabi=ilp32", "-nostdlib", "-nostartfiles", *cflags,
           "-T", f"{REPO}/sw/link.ld", f"{REPO}/sw/crt0.S", prefix + ".s", "-o", prefix + ".elf"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)


def main():
    prefix, src, cflags = sys.argv[1], sys.argv[2], sys.argv[3].split()
    s = prefix + ".orig.s"
    subprocess.run([GCC, "-I", f"{REPO}/sw", "-march=rv32imc", "-mabi=ilp32", *cflags, "-S",
                    f"{REPO}/{src}", "-o", s], check=True)
    lines = open(s).read().splitlines()
    loops = []                                   # (setup line, body instruction count)
    for i, l in enumerate(lines):
        m = SETUP.match(l)
        if m:
            loops.append([i, eval(m[2], {}) - 1])   # immediate = body + 1 when all 32-bit
    if not loops:
        sys.exit("no loop-0 cv.setup found")
    # insert the .option lines from the bottom up so earlier indices stay valid
    keep32 = set()                               # body lines forced to stay 32-bit (parity fix)
    for attempt in range(2):
        new = list(lines)
        for i, n in sorted(loops, reverse=True):
            b = body_lines(lines, i, n)
            for j in sorted(b[:-2], reverse=True):
                if j in keep32:
                    new[j] = ".option norvc\n" + new[j] + "\n.option rvc"
            new.insert(b[-2], ".option norvc")
            new.insert(i + 1, ".option rvc")
        new = "\n".join(new).splitlines()
        build(prefix, new, cflags)
        ins, sus = disasm(prefix + ".elf"), setups(None, prefix + ".elf")
        assert len(sus) == len(loops), (sus, loops)
        addr_idx = {a: k for k, (a, _) in enumerate(ins)}
        odd = []
        report = []
        for (i, n), pc in zip(loops, sus):
            k = addr_idx[pc]
            body = ins[k + 1:k + 1 + n]
            end = ins[k + 1 + n][0]
            nbytes = end - pc - 4
            report.append((pc, n, sum(sz == 2 for _, sz in body), nbytes, end))
            if nbytes % 4:
                odd.append((i, n))
        if not odd:
            break
        for i, n in odd:                          # keep the last compressible line 32-bit
            b = body_lines(lines, i, n)
            k = addr_idx[sus[[x[0] for x in loops].index(i)]]
            body = ins[k + 1:k + 1 + n]
            last_c = max(p for p, (_, sz) in enumerate(body) if sz == 2)
            keep32.add(b[last_c])
    else:
        sys.exit("parity fix failed")
    # final pass: rewrite the immediates to the real end
    imm = {i: (r[4] - r[0]) // 4 for (i, _), r in zip(loops, report)}
    fixed = []
    for idx, l in enumerate(lines):
        m = SETUP.match(l)
        fixed.append(m[1] + str(imm[idx]) if m else l)
    lines = fixed
    new = list(lines)
    for i, n in sorted(loops, reverse=True):
        b = body_lines(lines, i, n)
        for j in sorted(b[:-2], reverse=True):
            if j in keep32:
                new[j] = ".option norvc\n" + new[j] + "\n.option rvc"
        new.insert(b[-2], ".option norvc")
        new.insert(i + 1, ".option rvc")
    build(prefix, "\n".join(new).splitlines(), cflags)
    # verify: same layout as the measured pass, last two 32-bit at end-8 / end-4, aligned
    ins, sus = disasm(prefix + ".elf"), setups(None, prefix + ".elf")
    addr_idx = {a: k for k, (a, _) in enumerate(ins)}
    ok = True
    for (i, n), pc in zip(loops, sus):
        k = addr_idx[pc]
        body, end = ins[k + 1:k + 1 + n], ins[k + 1 + n][0]
        raw = subprocess.run([OBJDUMP, "-d", prefix + ".elf"], capture_output=True, text=True).stdout
        w = int(re.search(rf"^\s*{pc:x}:\s+([0-9a-f]{{8}})", raw, re.M)[1], 16)
        good = (pc + ((w >> 20) << 2) == end and pc % 4 == 0 and end % 4 == 0
                and [(a, sz) for a, sz in body[-2:]] == [(end - 8, 4), (end - 4, 4)])
        ok &= good
        print(f"loop at {pc:#x}: {n} instr, {sum(sz == 2 for _, sz in body)} compressed, "
              f"{(end - pc - 4) // 4} words (was {n}) -> {'ok' if good else 'BAD'}")
    subprocess.run([OBJCOPY, "-O", "binary", prefix + ".elf", prefix + ".bin"], check=True)
    with open(prefix + ".hex", "w") as f:
        subprocess.run(["python3", f"{REPO}/sw/bin2hex.py", prefix + ".bin"], stdout=f, check=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
