"""How much does the speed of unrelated patterns depend on the build?

noise.py MAIN_1 MAIN_2 PATCHED_1 PATCHED_2 CORPUS BENCHMARKS PYPERF_SITE

All four interpreters are built separately with PGO on the same machine.
"""
import json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
names = ['main 1', 'main 2', 'patched 1', 'patched 2']
exes = dict(zip(names, map(os.path.abspath, sys.argv[1:5])))
corpus, benchmarks, site = map(os.path.abspath, sys.argv[5:8])
out = os.path.join(tempfile.mkdtemp(), 'out.json')
pairs = [('main 1', 'main 2'), ('patched 1', 'patched 2'),
         ('main 1', 'patched 1'), ('main 2', 'patched 2'), ('main 1', 'patched 2'), ('main 2', 'patched 1')]

for mode in 'files', 'files_ucs2', 'lines':
    runs = {name: [] for name in names}
    for i in range(3):
        for name in names if i % 2 == 0 else names[::-1]:
            subprocess.run([exes[name], os.path.join(HERE, 'worker.py'), mode, corpus, out], check=True)
            with open(out) as f:
                runs[name].append(json.load(f))
    rows = runs['patched 1'][0]
    # patterns which do not use the new code
    unrelated = [i for i in range(len(rows)) if not rows[i][4] & 8]
    for column, method in ((1, 'search'), (2, 'findall')):
        if mode == 'lines' and method == 'findall':
            continue
        t = {name: [min(run[i][column] for run in runs[name]) for i in range(len(rows))] for name in names}
        print(f'\n{mode} {method}: {len(unrelated)} patterns which do not use the new code (of {len(rows)})')
        print('| compared | total | median pattern | >10% slower | >10% faster | slowest | all patterns |')
        print('|---|---|---|---|---|---|---|')
        for a, b in pairs:
            r = [t[a][i] / t[b][i] for i in unrelated]
            total = sum(t[a][i] for i in unrelated) / sum(t[b][i] for i in unrelated)
            print(f'| {a} -> {b} | {total:.3f}x | {statistics.median(r):.3f}x | {sum(x < 1/1.1 for x in r)} | {sum(x > 1.1 for x in r)} '
                  f'| {min(r):.2f}x | {sum(t[a])/sum(t[b]):.2f}x |', flush=True)

env = dict(os.environ, PYTHONPATH=site, PYTHONWARNINGS='ignore')
print('\n| pyperformance, ms |', ' | '.join(names), '|')
print('|---|---|---|---|---|')
for bench in 'regex_v8', 'regex_dna', 'regex_effbot', 'regex_compile', 'richards', 'deltablue', 'nbody':
    values = {name: [] for name in names}
    for i in range(2):
        for name in names if i % 2 == 0 else names[::-1]:
            if os.path.exists(out):
                os.remove(out)
            subprocess.run([exes[name], os.path.join(benchmarks, f'bm_{bench}', 'run_benchmark.py'), '--fast', '-q',
                            '--inherit-environ', 'PYTHONPATH,PYTHONWARNINGS', '-o', out],
                           check=True, env=env, stdout=subprocess.DEVNULL)
            with open(out) as f:
                values[name] += [v for run in json.load(f)['benchmarks'][0]['runs'] for v in run.get('values', ())]
    print(f'| {bench} |', ' | '.join(f'{statistics.median(values[name])*1e3:.2f}' for name in names), '|', flush=True)
