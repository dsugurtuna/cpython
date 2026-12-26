"""Compare two interpreters: compare.py BASE PATCHED CORPUS [PYPERFORMANCE_BENCHMARKS PYPERF_SITE]"""
import json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
base, patched, corpus = map(os.path.abspath, sys.argv[1:4])
tmp = tempfile.mkdtemp()
lines = []

def say(*args):
    lines.append(' '.join(map(str, args)))
    print(lines[-1], flush=True)

def alternate(mode, rounds=3):
    results = {base: [], patched: []}
    for i in range(rounds):
        for exe in (base, patched) if i % 2 == 0 else (patched, base):
            out = os.path.join(tmp, 'out.json')
            subprocess.run([exe, os.path.join(HERE, 'worker.py'), mode, corpus, out], check=True)
            with open(out) as f:
                results[exe].append(json.load(f))
    return results[base], results[patched]

say('| patterns from real code | method | main | patched | ratio | without the heaviest | >1.2x faster | >10% slower | noise |')
say('|---|---|---|---|---|---|---|---|---|')
slow = []
differences = 0
for mode in 'files', 'files_ucs2', 'lines':
    A, B = alternate(mode)
    n = len(A[0])
    differences += sum(len({run[i][3] for run in A + B}) > 1 for i in range(n))
    for column, method in ((1, 'search'), (2, 'findall')):
        if mode == 'lines' and method == 'findall':
            continue
        a = [min(run[i][column] for run in A) for i in range(n)]
        b = [min(run[i][column] for run in B) for i in range(n)]
        # the same interpreter against itself shows how noisy the machine is
        noise = sum(run[column] for run in A[0]) / sum(run[column] for run in A[1])
        top = max(range(n), key=lambda i: a[i] - b[i])
        rest = (sum(a) - a[top]) / (sum(b) - b[top])
        say(f'| {mode} | {method} | {sum(a)*1e3:.1f} ms | {sum(b)*1e3:.1f} ms | {sum(a)/sum(b):.2f}x | {rest:.2f}x '
            f'| {sum(x > 1.2*y for x, y in zip(a, b))} | {sum(y > 1.1*x for x, y in zip(a, b))} | {noise:.2f}x |')
        for i in range(n):
            if b[i] > 1.1 * a[i]:
                kind = {1: 'prefix', 3: 'prefix', 4: 'charset', 8: 'required', 12: 'required'}.get(B[0][i][4], 'none')
                slow.append((a[i] / b[i], mode, method, kind, A[0][i][0]))
say()
say(f'Result differences: {differences}')
say()
say('Patterns more than 10% slower, by kind:')
for mode in 'files', 'files_ucs2', 'lines':
    kinds = [s[3] for s in slow if s[1] == mode]
    say(f'* {mode}:', ', '.join(f'{k} {kinds.count(k)}' for k in sorted(set(kinds))) or 'none')
for ratio, mode, method, kind, pattern in sorted(slow)[:12]:
    say(f'* {ratio:.2f}x {mode} {method} {kind} `{pattern[:70]!r}`')
say()
say('| single search | main | patched | ratio |')
say('|---|---|---|---|')
A, B = alternate('micro')
for i in range(len(A[0])):
    a, b = (min(run[i][1] for run in R) * 1e6 for R in (A, B))
    say(f'| `{A[0][i][0]}` | {a:.3f} us | {b:.3f} us | {a/b:.2f}x |')

if len(sys.argv) > 5:
    benchmarks, site = map(os.path.abspath, sys.argv[4:6])
    env = dict(os.environ, PYTHONPATH=site, PYTHONWARNINGS='ignore')
    say()
    say('| pyperformance | main | patched | ratio |')
    say('|---|---|---|---|')
    for name in 'regex_v8', 'regex_dna', 'regex_effbot', 'regex_compile':
        values = {base: [], patched: []}
        for i in range(2):
            for exe in base, patched:
                out = os.path.join(tmp, f'{name}-{len(values[base])}-{len(values[patched])}.json')
                subprocess.run([exe, os.path.join(benchmarks, f'bm_{name}', 'run_benchmark.py'), '--fast', '-q',
                                '--inherit-environ', 'PYTHONPATH,PYTHONWARNINGS', '-o', out],
                               check=True, env=env, stdout=subprocess.DEVNULL)
                with open(out) as f:
                    runs = json.load(f)['benchmarks'][0]['runs']
                values[exe] += [v for run in runs for v in run.get('values', ())]
        a, b = (statistics.median(values[exe]) * 1e3 for exe in (base, patched))
        say(f'| {name} | {a:.2f} ms | {b:.2f} ms | {a/b:.2f}x |')

if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
    with open(summary, 'a', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
