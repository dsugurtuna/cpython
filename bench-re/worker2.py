"""Like worker.py, but without extension modules: worker2.py MODE OUTPUT"""
import json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
clock = time.perf_counter
mode, output = sys.argv[1:]
with open(os.path.join(HERE, 'texts.json'), encoding='utf-8') as f:
    texts = json.load(f)[mode]
with open(os.path.join(HERE, 'patterns.json'), encoding='utf-8') as f:
    patterns = json.load(f)

def info_flags(pattern, flags):
    code = []
    p = re._parser.parse(pattern, flags)
    re._optimizer._compile_info(code, p, p.state.flags)
    return code[2] if len(code) > 2 else 0

rows = []
for pattern, flags in patterns:
    search = re.compile(pattern, flags).search
    best = 1e9
    for _ in range(4):
        t = clock()
        for text in texts:
            search(text)
        best = min(best, clock() - t)
    rows.append([pattern, best, info_flags(pattern, flags)])
with open(output, 'w') as f:
    json.dump(rows, f)
