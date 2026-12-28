import os, re, sys, json

root = sys.argv[1]
scripts = os.path.join(root, 'scripts')

files = {}
for dp, dn, fn in os.walk(scripts):
    for f in fn:
        if f.endswith('.lua'):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace('\\', '/').lower()
            files[rel] = p

REQ = re.compile(r"""require\s*\(?\s*(['"])([^'"]+)\1\s*\)?""")

def mod_to_path(m):
    return m.replace('.', '/').lower() + '.lua'

graph = {}   # rel -> list of (line, indent, module, path_or_None, toplevel)
sizes = {}
for rel, p in files.items():
    with open(p, 'r', encoding='utf-8', errors='replace') as fh:
        lines = fh.read().split('\n')
    sizes[rel] = os.path.getsize(p)
    deps = []
    # crude function-depth tracker to tell top-level requires from lazy ones
    depth = 0
    for i, line in enumerate(lines, 1):
        code = line.split('--')[0] if not line.strip().startswith('--') else ''
        for m in REQ.finditer(code):
            mod = m.group(2)
            path = mod_to_path(mod)
            indent = len(line) - len(line.lstrip())
            deps.append((i, indent, mod, path if path in files else None))
    graph[rel] = deps

mode = sys.argv[2] if len(sys.argv) > 2 else 'closure'

def closure(entry, top_only):
    seen = []
    seenset = set()
    stack = [entry]
    while stack:
        cur = stack.pop()
        if cur in seenset: continue
        seenset.add(cur)
        seen.append(cur)
        for (ln, indent, mod, path) in graph.get(cur, []):
            if path is None: continue
            if top_only and indent > 0: continue
            if path not in seenset:
                stack.append(path)
    return seen

if mode == 'dump':
    for rel in sorted(graph):
        print(f"== {rel} ({sizes[rel]} B)")
        for (ln, indent, mod, path) in graph[rel]:
            tag = 'TOP ' if indent == 0 else f'in{indent:<2}'
            ext = '' if path else '  [engine/absent]'
            print(f"   {ln:5d} {tag} {mod}{ext}")
elif mode == 'closure':
    entries = sys.argv[3:]
    for e in entries:
        e = e.lower()
        for top_only in (True, False):
            c = closure(e, top_only)
            tot = sum(sizes[x] for x in c)
            print(f"### {e} top_only={top_only}: {len(c)} modules, {tot} bytes")
            if '-v' in os.environ.get('RQV',''):
                for x in sorted(c):
                    print(f"     {sizes[x]:7d} {x}")
elif mode == 'union':
    # union closure of several entries
    top_only = sys.argv[3] == 'top'
    entries = [e.lower() for e in sys.argv[4:]]
    allc = set()
    for e in entries:
        allc |= set(closure(e, top_only))
    tot = sum(sizes[x] for x in allc)
    print(f"### union top_only={top_only}: {len(allc)} modules, {tot} bytes")
    for x in sorted(allc):
        print(f"     {sizes[x]:7d} {x}")
