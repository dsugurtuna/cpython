"""Is a difference between two builds caused by the change or by chance?

layout.py CORPUS DIRECTORY...

Every directory has a separately built interpreter.
"""
import json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
corpus = os.path.abspath(sys.argv[1])
exes = {os.path.basename(d.rstrip('/')): os.path.join(os.path.abspath(d), 'python') for d in sys.argv[2:]}
names = sorted(exes)
mains = [n for n in names if n.startswith('main')]
out = os.path.join(tempfile.mkdtemp(), 'out.json')

def run(script, *args, rounds=3):
    runs = {name: [] for name in names}
    for i in range(rounds):
        for name in names if i % 2 == 0 else names[::-1]:
            subprocess.run([exes[name], os.path.join(HERE, script), *args, out], check=True)
            with open(out) as f:
                runs[name].append(json.load(f))
    return runs

runs = run('loops.py')
loops = list(runs[names[0]][0])
print('\nns per character')
print('| loop |', ' | '.join(names), '|')
print('|---|' + '---|' * len(names))
for loop in loops:
    print(f'| {loop} |', ' | '.join(f'{min(r[loop] for r in runs[name]):.3f}' for name in names), '|')

for mode in 'files', 'lines':
    runs = run('worker.py', mode, corpus)
    rows = runs[next(n for n in names if n.startswith('patched'))][0]
    kinds = {
        'prefix': [i for i, r in enumerate(rows) if not r[4] & 8 and r[4] & 1],
        'charset': [i for i, r in enumerate(rows) if not r[4] & 8 and r[4] & 4],
        'other': [i for i, r in enumerate(rows) if not r[4] & 13],
    }
    unrelated = sorted(sum(kinds.values(), []))
    t = {name: [min(run[i][1] for run in runs[name]) for i in range(len(rows))] for name in names}
    # compare with the median of the builds without the change
    ref = [statistics.median(t[name][i] for name in mains) for i in range(len(rows))]
    print(f'\n{mode}, search: times faster than the median of the {len(mains)} builds of main')
    print('| build |', ' | '.join(f'{k} ({len(v)})' for k, v in kinds.items()),
          '| median pattern | >10% slower | >10% faster | with the new code |')
    print('|---|' + '---|' * (len(kinds) + 4))
    new = [i for i, r in enumerate(rows) if r[4] & 8]
    for name in names:
        r = [ref[i] / t[name][i] for i in unrelated]
        cells = [f'{statistics.geometric_mean(ref[i] / t[name][i] for i in v):.3f}x' for v in kinds.values()]
        print(f'| {name} |', ' | '.join(cells), f'| {statistics.median(r):.3f}x | {sum(x < 1/1.1 for x in r)} '
              f'| {sum(x > 1.1 for x in r)} | {sum(ref[i] for i in new) / sum(t[name][i] for i in new):.2f}x |', flush=True)
