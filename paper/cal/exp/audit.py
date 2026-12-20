"""Recheck the kernel evidence for Section IV using the local build and TC tag.

Run after sweep.sh, before compiling the letter. Only the three fetch examples
need the simulator. No source files, archived runs or formal jobs are modified.
"""
import csv
import re
import subprocess
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
build = here / 'build'
gen = here.parent / 'gen'
simulator = root / 'harness/obj_pulp/Vcv32e40p_core'


def require(ok, message):
    if not ok:
        raise ValueError(message)


# TC's original wait sweep, with two variants for each kernel, shape and wait.
text = subprocess.check_output(
    ['git', 'show', 'v1.3-tc-submission:results/ifetch_latency_sweep.txt'],
    cwd=root, text=True)
tc = {}
for line in text.splitlines():
    if line.startswith('### IWAIT='):
        wait = int(line.split('=')[1])
    elif line and line[0].isdigit():
        shape, name, cycles, checksum = line.split()
        kernel, variant = name.rsplit('_', 1)
        tc[kernel, shape, wait, variant] = int(cycles), int(checksum)

with (here / 'results.csv').open() as file:
    rows = list(csv.DictReader(file))
cal = {(r['kernel'], r['shape'], int(r['iwait']), r['variant']):
       (int(r['cycles']), int(r['checksum'])) for r in rows}
cases = {(k, s) for k, s, _, _ in tc}
expected = {(k, s, w, v) for k, s in cases for w in range(4) for v in ('rv', 'xp')}
require(len(cases) == 10 and tc.keys() == expected, 'Incomplete TC baseline')
require(len(rows) == len(cal) and cal.keys() == expected | {
    (k, s, w, 'xprvc') for k, s in cases for w in range(4)}, 'Incomplete CAL sweep')
require(all(cal[key] == value for key, value in tc.items()), 'TC baseline mismatch')


def body(name):
    """Locate loop 0 in these flat images. Decode lengths through its exclusive end."""
    data = (build / (name + '.bin')).read_bytes()
    image = b''.join(int(word, 16).to_bytes(4, 'little')
                     for word in (build / (name + '.hex')).read_text().split())
    require(image == data + bytes(-len(data) % 4), 'Hex mismatch ' + name)
    def word(pc):
        return int.from_bytes(data[pc:pc+4], 'little')
    setups = [pc for pc in range(0, len(data)-3, 4) if word(pc) & 0x7fff == 0x472b]
    require(len(setups) == 1, 'Expected one cv.setup ' + name)
    pc = setups[0]
    end = pc + 4 * (word(pc) >> 20)
    pc += 4
    require(pc < end <= len(data), 'Invalid end ' + name)
    ops = []
    while pc < end:
        w = word(pc)
        width = 4 if w & 3 == 3 else 2
        ops.append(w if width == 4 else w & 0xffff)
        pc += width
    require(pc == end and len(ops) >= 3 and all(w & 3 == 3 for w in ops[-2:]),
            'Invalid loop suffix ' + name)
    return ops


# Match ADD and the two equivalent register-move encodings used by these kernels.
tally = Counter()
for kernel, shape in sorted(cases):
    stem = kernel + '_' + shape
    before, after = body(stem + '_xp'), body(stem + '_xprvc')
    require(len(before) == len(after), 'Instruction count changed ' + stem)
    for i, (orig, w) in enumerate(zip(before, after)):
        require(orig & 3 == 3, 'Compressed baseline ' + stem)
        if w & 3 == 3:
            require(orig == w, f'Changed word {stem} at {i}')
            tally['unchanged'] += 1
            continue
        rd, rs = (w >> 7) & 31, (w >> 2) & 31
        require(w & 0xe003 == 0x8002 and rd and rs, f'Unknown RVC {stem} at {i}')
        if w & 0x1000:  # c.add rd,rs matches add rd,rd,rs
            match = (rs << 20) | (rd << 15) | (rd << 7) | 0x33
            tally['add'] += 1
        else:           # c.mv rd,rs matches addi rd,rs,0
            match = (rs << 15) | (rd << 7) | 0x13
            tally['mv'] += 1
        require(orig == match, f'Changed operation {stem} at {i}')
    if kernel == 'pw':
        pw_wide = sum((w & 0xfe00707f) == 0x33 for w in after)
        pw_narrow = sum((w & 0xf003) == 0x9002 for w in after)
        require(pw_wide == 1 and pw_narrow == 14, 'Review pointwise addition counts')

numbers = dict(BaselineRuns=len(tc), NewRuns=len(cal)-len(tc), BodyPairs=len(cases),
               OpPairs=sum(tally.values()), UnchangedWords=tally['unchanged'],
               AddPairs=tally['add'], MovePairs=tally['mv'], PwNarrow=pw_narrow)
for variant, label in [('rv','Rv'), ('xp','Spec'), ('xprvc','Rvc')]:
    image = build / f'scalar_8x16x16_{variant}.hex'
    output = subprocess.check_output([str(simulator), '--hex', str(image), '--cycles',
                                     '5000000', '--wait', '0', '--iwait', '1'],
                                     stderr=subprocess.STDOUT, text=True, timeout=30)
    cycles, fetches = map(int, re.search(r'MEASURED (\d+) cycles.*ifetch=(\d+)',output).groups())
    checksum = int(re.search(r'value = (\d+)',output)[1])
    require((cycles,checksum) == cal['scalar','8x16x16',1,variant], 'Replay mismatch')
    require(2 * fetches == cycles, 'Review the fetch/cycle example')
    numbers['Fetch' + label] = fetches

gen.mkdir(exist_ok=True)
with (gen / 'audit.tex').open('w') as file:
    print('% Generated by exp/audit.py from TC and CAL measurements', file=file)
    for key, value in numbers.items():
        formatted = f'{value:,}'.replace(',', '{,}')
        print(r'\newcommand{\%s}{%s}' % (key, formatted), file=file)
print(numbers)
