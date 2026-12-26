"""Speed of the simple loops of re, ns per character: loops.py OUTPUT"""
import json, re, sys, time

clock = time.perf_counter
N = 50_000
ones = 'x' * N
cases = {
    'prefix': ('Key-', 'search', ones),
    'prefix + rest': (r'Key-\d', 'search', ones),
    '1 character prefix': (r'K\d', 'search', ones),
    'charset': (r'[KQ]\d', 'search', ones),
    'general': (r'(?:K|\d)\Z', 'search', ones),
    'prefix, first char is common': ('xy', 'search', ones),
    '[^=]*': ('[^=]*', 'match', ones),
    r'\w*': (r'\w*', 'match', ones),
    '.*': ('.*', 'match', ones),
    '[a-z]*': ('[a-z]*', 'match', ones),
    'x*': ('x*', 'match', ones),
    '(?:xx)*': ('(?:xx)*', 'match', ones[:5000]),
    r'x*?\Z': (r'x*?\Z', 'match', ones),
}
result = {}
for name, (pattern, method, text) in cases.items():
    for kind, t in ('ucs1', text), ('ucs2', text + '\u4e2d'):
        func = getattr(re.compile(pattern), method)
        best = 1e9
        for _ in range(60):
            start = clock()
            func(t)
            best = min(best, clock() - start)
        result[f'{name} ({kind})'] = best / len(t) * 1e9
with open(sys.argv[1], 'w') as f:
    json.dump(result, f)
