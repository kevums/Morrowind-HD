import importlib.util, sys, os, re
src = open(r'H:\OpenMW PS3\claude\v528\backend\build_backend.py', 'r', encoding='utf-8').read()
# Pull the literal anchors out of the script text without executing it.
import ast
tree = ast.parse(src)
consts = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
        consts[node.targets[0].id] = node.value.value
anchors = {k: consts[k] for k in ('PLANES_BEGIN', 'PLANES_END', 'VISIBLE')}
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'once' and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
        anchors['once@%d' % node.lineno] = node.args[1].value
for label, p in (('claude v526 frozen', r'H:\OpenMW PS3\claude\v526\backend\backend-frozen.cpp'),
                 ('codex bridge535a', r'H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics\splitscreen-backend-526-bridge535a\backend.cpp')):
    raw = open(p, 'rb').read()
    text = raw.decode('utf-8', 'replace')
    lf = text.replace('\r\n', '\n')
    print(label, 'crlf', raw.count(b'\r\n'), {k: (text.count(v), lf.count(v)) for k, v in anchors.items()})
