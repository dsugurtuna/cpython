"""Change the source for one variant of the experiment: perturb.py NAME"""
import re, sys

name = sys.argv[1]

def sub(path, old, new):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    assert s.count(old) == 1, (path, old, s.count(old))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s.replace(old, new))

if m := re.search(r'nops(\d+)', name):
    # move the loops of the search function by some bytes
    sub('Modules/_sre/sre_lib.h',
        '    int flags = 0;\n    INIT_TRACE(state);\n',
        '    int flags = 0;\n    INIT_TRACE(state);\n'
        f'    __asm__ volatile (".nops {m[1]}");\n')
if name.endswith('check'):
    # an additional check in the caller, which is never true
    sub('Modules/_sre/sre.c',
        'sre_search(SRE_STATE* state, SRE_CODE* pattern)\n{\n',
        'sre_search(SRE_STATE* state, SRE_CODE* pattern)\n{\n'
        '    if (pattern[0] == SRE_OP_INFO && (pattern[2] & 0x100))\n        return 0;\n')
if name.endswith('noinline'):
    # keep the caller small
    sub('Modules/_sre/sre.c', '''\
    if (pattern[0] == SRE_OP_INFO && (pattern[2] & SRE_INFO_REQUIRED)) {
        int found;
        if (state->charsize == 1)
            found = sre_ucs1_contains_required(state, pattern);
        else if (state->charsize == 2)
            found = sre_ucs2_contains_required(state, pattern);
        else
            found = sre_ucs4_contains_required(state, pattern);
        if (!found)
            return 0;
    }
''', '''\
    if (pattern[0] == SRE_OP_INFO && (pattern[2] & SRE_INFO_REQUIRED)
        && !sre_contains_required(state, pattern))
    {
        return 0;
    }
''')
    sub('Modules/_sre/sre.c', '''\
LOCAL(Py_ssize_t)
sre_search(SRE_STATE* state, SRE_CODE* pattern)
''', '''\
/* check that the literal which is a part of every match occurs in the string */
static Py_NO_INLINE int
sre_contains_required(SRE_STATE* state, SRE_CODE* pattern)
{
    if (state->charsize == 1)
        return sre_ucs1_contains_required(state, pattern);
    if (state->charsize == 2)
        return sre_ucs2_contains_required(state, pattern);
    assert(state->charsize == 4);
    return sre_ucs4_contains_required(state, pattern);
}

LOCAL(Py_ssize_t)
sre_search(SRE_STATE* state, SRE_CODE* pattern)
''')
