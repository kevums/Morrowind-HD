import re


def clean(n):
    """A readable function name without its argument list."""
    n = re.sub(r'\(anonymous namespace\)::', '', n)
    d = 0
    cut = len(n)
    for i, c in enumerate(n):
        if c == '<':
            d += 1
        elif c == '>' and n[i - 1] != '-':
            d -= 1
        elif c == '(' and d == 0 and i > 0 and not n[:i].endswith('operator'):
            cut = i
            break
    s = n[:cut]
    tail = ' ' + n[n.rindex('{lambda'):][:30] if '{lambda' in n and '{lambda' not in s else ''
    return (s + tail)[:140]
