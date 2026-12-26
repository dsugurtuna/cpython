"""Compare the patterns which do not use the new code in many builds.

layout2.py DIRECTORY...

Every directory has a separately built interpreter.
"""
import json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
exes = {os.path.basename(d.rstrip('/')): os.path.join(os.path.abspath(d), 'python') for d in sys.argv[1:]}
names = sorted(exes)
mains = [n for n in names if n.startswith('main')]
patched = [n for n in names if n.startswith('patched')]
out = os.path.join(tempfile.mkdtemp(), 'out.json')
mean = statistics.geometric_mean

for mode in 'files', 'files_ucs2', 'lines':
    runs = {name: [] for name in names}
    for i in range(5):
        for name in names if i % 2 == 0 else names[::-1]:
            subprocess.run([exes[name], os.path.join(HERE, 'worker2.py'), mode, out], check=True)
            with open(out) as f:
                runs[name].append(json.load(f))
    rows = runs[patched[0]][0]
    t = {name: [min(run[i][1] for run in runs[name]) for i in range(len(rows))] for name in names}
    for name in names:
        print('RAW', mode, name, *(f'{x * 1e9:.0f}' for x in t[name]))
    kinds = {
        'prefix': [i for i, r in enumerate(rows) if not r[2] & 8 and r[2] & 1],
        'charset': [i for i, r in enumerate(rows) if not r[2] & 8 and r[2] & 4],
        'other': [i for i, r in enumerate(rows) if not r[2] & 13],
    }
    unrelated = sorted(sum(kinds.values(), []))
    ref = [statistics.median(t[name][i] for name in mains) for i in range(len(rows))]
    print(f'\n{mode}: times faster than the median of the {len(mains)} builds of main')
    print('| build |', ' | '.join(f'{k} ({len(v)})' for k, v in kinds.items()), '| >10% slower | >10% faster |')
    print('|---|' + '---|' * (len(kinds) + 2))
    for name in names:
        r = [ref[i] / t[name][i] for i in unrelated]
        cells = [f'{mean(ref[i] / t[name][i] for i in v):.3f}x' for v in kinds.values()]
        print(f'| {name} |', ' | '.join(cells), f'| {sum(x < 1/1.1 for x in r)} | {sum(x > 1.1 for x in r)} |')
    q = {i: mean(t[n][i] for n in mains) / mean(t[n][i] for n in patched) for i in unrelated}
    slower = [i for i in unrelated if min(t[n][i] for n in patched) > max(t[n][i] for n in mains)]
    faster = [i for i in unrelated if max(t[n][i] for n in patched) < min(t[n][i] for n in mains)]
    print(f'average of the patched builds: {mean(q.values()):.3f}x; {sum(x < 1/1.1 for x in q.values())} patterns >10% slower, '
          f'{sum(x > 1.1 for x in q.values())} >10% faster')
    print(f'slower in every patched build than in every build of main: {len(slower)}, faster: {len(faster)}')
    for i in sorted(unrelated, key=q.get)[:12]:
        kind = next(k for k, v in kinds.items() if i in v)
        m, p = [t[n][i] * 1e6 for n in mains], [t[n][i] * 1e6 for n in patched]
        print(f'  {q[i]:.2f}x {kind:8} main {min(m):.0f}..{max(m):.0f} us, patched {min(p):.0f}..{max(p):.0f} us  {rows[i][0]!r:.70}')
    sys.stdout.flush()
