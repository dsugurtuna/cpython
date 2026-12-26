"""Speed of the simple loops of re in many builds.

loops_table.py DIRECTORY...

Every directory has a separately built interpreter.
"""
import json, os, statistics, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
exes = {os.path.basename(d.rstrip('/')): os.path.join(os.path.abspath(d), 'python') for d in sys.argv[1:]}
names = sorted(exes)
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
