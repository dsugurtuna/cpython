"""Time re searches in the running interpreter: worker.py MODE CORPUS OUTPUT"""
import glob, hashlib, json, os, random, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
clock = time.perf_counter
mode, corpus, output = sys.argv[1:]
random.seed(7)

def read(pattern, count):
    names = sorted(glob.glob(os.path.join(corpus, pattern), recursive=True),
                   key=lambda s: s.replace(os.sep, '/'))
    random.shuffle(names)
    return [open(n, encoding='utf-8', errors='replace').read() for n in names[:count]]

def best(func, texts, repeat):
    result = 1e9
    for _ in range(repeat):
        t = clock()
        for text in texts:
            func(text)
        result = min(result, clock() - t)
    return result

def info_flags(pattern, flags):
    code = []
    p = re._parser.parse(pattern, flags)
    re._optimizer._compile_info(code, p, p.state.flags)
    return code[2] if len(code) > 2 else 0

def real():
    py, rst = read('Lib/**/*.py', 60), read('Doc/**/*.rst', 60)
    if mode == 'lines':
        texts = [l for t in py + rst for l in t.splitlines(True) if l.strip()]
        random.shuffle(texts)
        texts = texts[:600]
    else:
        texts = [t[:20000] for t in py[:6] + rst[:6]]
        if mode == 'files_ucs2':
            texts = [t + '\u4e2d' for t in texts]
    with open(os.path.join(HERE, 'patterns.json')) as f:
        patterns = json.load(f)
    rows = []
    for pattern, flags in patterns:
        c = re.compile(pattern, flags)
        digest = hashlib.sha256()
        for text in texts:
            m = c.search(text)
            digest.update(repr(m and m.regs).encode())
            if mode != 'lines':
                digest.update(repr([m.regs for m in c.finditer(text)]).encode())
        search = best(c.search, texts, 5)
        findall = search if mode == 'lines' else best(c.findall, texts, 3)
        rows.append([pattern, search, findall, digest.hexdigest(), info_flags(pattern, flags)])
    return rows

def micro():
    words = [''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=random.randint(2, 9)))
             for _ in range(5000)]
    text = ' '.join(words)
    log = '\n'.join(f'2026-12-26 03:{i//60%60:02}:{i%60:02} INFO worker-{i%8} request id={i*7919} took {i%97} ms'
                    for i in range(3000))
    cases = [
        ('short miss', r'\w+@\w+', 'hello world', 'search'),
        ('short hit', r'\w+@\w+', 'foo@bar', 'search'),
        ('short miss, 3 characters', r'\s*=', 'abc', 'search'),
        ('common literal', r'\w+ \w+', text, 'findall'),
        ('no literal', r'(\w+)', text, 'findall'),
        ('literal prefix', r'id=(\d+)', log, 'findall'),
        ('literal in every line', r'(\d+) ms', log, 'findall'),
        ('log miss', r'(\w+)-(\d+) .* ERROR', log, 'search'),
        ('log miss', r'\S+@\S+', log, 'search'),
        ('log miss', r'\d+\.\d+\.\d+\.\d+', log, 'search'),
        ('hit at the end', r'\w+=\w+', text + ' key=value', 'search'),
        ('quadratic miss', r'\s+,', ' ' * 5000, 'search'),
    ]
    rows = []
    for name, pattern, string, method in cases:
        func = getattr(re.compile(pattern), method)
        t = clock(); func(string); t = clock() - t
        loops = max(1, int(0.002 / max(t, 5e-8)))
        elapsed = best(func, [string] * loops, 40 if t < .01 else 5) / loops
        rows.append([f'{name}: {pattern}', elapsed, elapsed, '', 0])
    return rows

rows = micro() if mode == 'micro' else real()
with open(output, 'w') as f:
    json.dump(rows, f)
