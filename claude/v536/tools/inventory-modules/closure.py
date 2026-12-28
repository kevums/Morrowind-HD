import os, re, sys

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
graph, sizes, code_bytes, raw_names = {}, {}, {}, {}
def strip_comments(src):
    # remove block comments and line comments (rough; ignores strings containing --)
    src = re.sub(r'--\[\[.*?\]\]', '', src, flags=re.S)
    out = []
    for line in src.split('\n'):
        s = line
        i = s.find('--')
        if i >= 0:
            # keep if inside a quote (very rough)
            pre = s[:i]
            if pre.count("'") % 2 == 0 and pre.count('"') % 2 == 0:
                s = pre
        s = s.strip()
        if s:
            out.append(s)
    return '\n'.join(out)
for rel, p in files.items():
    src = open(p, 'r', encoding='utf-8', errors='replace').read()
    sizes[rel] = os.path.getsize(p)
    code = strip_comments(src)
    code_bytes[rel] = len(code.encode('utf-8'))
    deps = []
    for i, line in enumerate(src.split('\n'), 1):
        c = line.split('--')[0] if not line.strip().startswith('--') else ''
        for m in REQ.finditer(c):
            mod = m.group(2)
            path = mod.replace('.', '/').lower() + '.lua'
            if path in files:
                deps.append((mod, path))
                raw_names.setdefault(path, set()).add(mod)
    graph[rel] = deps

MENU_SKIP = {
    ('scripts/uitoolkit/helpers.lua', 'scripts/uitoolkit/config/player.lua'),
    ('scripts/uitoolkit/tooltips/builders.lua', 'scripts/uitoolkit/tooltips/utils.lua'),
    ('scripts/uitoolkit/toolkit.lua', 'scripts/uitoolkit/window_manager.lua'),
    ('scripts/uitoolkit/toolkit.lua', 'scripts/uitoolkit/popups.lua'),
    ('scripts/uitoolkit/toolkit.lua', 'scripts/uitoolkit/tooltips/tweaks.lua'),
}
def closure(entry, ctx):
    seen, order, stack = set(), [], [entry]
    while stack:
        cur = stack.pop()
        if cur in seen: continue
        seen.add(cur); order.append(cur)
        for mod, path in graph.get(cur, []):
            if ctx == 'MENU' and (cur, path) in MENU_SKIP: continue
            if path not in seen: stack.append(path)
    return order

entries = [
 ('MENU',   'scripts/uitoolkit/create_layers.lua'),
 ('MENU',   'scripts/uitoolkit/toolkit.lua'),
 ('PLAYER', 'scripts/uitoolkit/toolkit.lua'),
 ('MENU',   'scripts/uitoolkit/tooltips/menu.lua'),
 ('MENU',   'scripts/uitoolkit/settings/renderers.lua'),
 ('MENU',   'scripts/uitoolkit/settings/menu.lua'),
 ('MENU',   'scripts/uitoolkit/tooltips/settings.lua'),
 ('PLAYER', 'scripts/uitoolkit/tooltips/player.lua'),
 ('PLAYER', 'scripts/uitoolkit/ui_mode_detect.lua'),
 ('MENU',   'scripts/inventoryextenderredone/settings/player.lua'),
 ('GLOBAL', 'scripts/inventoryextenderredone/settings/global.lua'),
 ('GLOBAL', 'scripts/inventoryextenderredone/settings/debug.lua'),
 ('GLOBAL', 'scripts/inventoryextenderredone/global.lua'),
 ('PLAYER', 'scripts/inventoryextenderredone/api.lua'),
 ('PLAYER', 'scripts/inventoryextenderredone/player.lua'),
 ('CUSTOM', 'scripts/inventoryextenderredone/autoequip.lua'),
 ('CONTAINER','scripts/inventoryextenderredone/container.lua'),
 ('GLOBAL', 'scripts/inventoryextenderredone/interop/held_light_boost/global.lua'),
 ('PLAYER', 'scripts/inventoryextender/api.lua'),
 ('GLOBAL', 'scripts/inventoryextender/global.lua'),
]
tot_by_ctx = {}
load_counts = {}
grand = 0; grand_code = 0
for ctx, e in entries:
    c = closure(e, ctx)
    b = sum(sizes[x] for x in c); cb = sum(code_bytes[x] for x in c)
    print(f"{ctx:9s} {e:62s} modules={len(c):3d} src={b:7d} B  code-only={cb:7d} B")
    if '-v' in sys.argv:
        for x in sorted(c, key=lambda x: -sizes[x])[:12]:
            print(f"            {sizes[x]:7d} {x}")
    if ctx not in ('CUSTOM','CONTAINER'):
        tot_by_ctx.setdefault(ctx, [0,0,0]); tot_by_ctx[ctx][0]+=len(c); tot_by_ctx[ctx][1]+=b; tot_by_ctx[ctx][2]+=cb
        grand += b; grand_code += cb
        for x in c: load_counts[x] = load_counts.get(x,0)+1
print()
for k,v in tot_by_ctx.items(): print(k, 'module-loads', v[0], 'src bytes', v[1], 'code-only bytes', v[2])
print('GRAND (persistent scripts) src bytes', grand, 'code-only', grand_code, 'distinct files', len(load_counts), 'distinct bytes', sum(sizes[x] for x in load_counts))
print()
print('Most duplicated modules (loads x size):')
for x,n in sorted(load_counts.items(), key=lambda kv: -kv[1]*sizes[kv[0]])[:25]:
    print(f"  x{n}  {sizes[x]:7d} B  = {n*sizes[x]:8d}  {x}")
never = sorted(set(files)-set(load_counts))
print('\nnever loaded by persistent scripts:', [ (x,sizes[x]) for x in never])
print('\nmodules required under more than one spelling:')
for p, names in raw_names.items():
    if len(names) > 1: print('  ', p, sorted(names))
