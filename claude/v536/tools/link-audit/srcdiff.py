import sys, hashlib, difflib
a, b = sys.argv[1], sys.argv[2]
show = len(sys.argv) > 3 and sys.argv[3] == 'show'
ctx = int(sys.argv[4]) if len(sys.argv) > 4 else 0
ra, rb = open(a, 'rb').read(), open(b, 'rb').read()
print('A', a, len(ra), hashlib.sha256(ra).hexdigest())
print('B', b, len(rb), hashlib.sha256(rb).hexdigest())
la = ra.decode('utf-8', 'replace').replace('\r\n', '\n').splitlines()
lb = rb.decode('utf-8', 'replace').replace('\r\n', '\n').splitlines()
print('CRLF A', ra.count(b'\r\n'), 'CRLF B', rb.count(b'\r\n'), 'lines', len(la), len(lb))
sm = difflib.SequenceMatcher(None, la, lb, autojunk=False)
rem = add = hunks = 0
out = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        continue
    hunks += 1
    rem += i2 - i1
    add += j2 - j1
    if show:
        out.append(f"@@ {tag} A[{i1+1}:{i2}] B[{j1+1}:{j2}]")
        for l in la[max(0, i1-ctx):i1]: out.append('  ' + l[:220])
        for l in la[i1:i2]: out.append('- ' + l[:220])
        for l in lb[j1:j2]: out.append('+ ' + l[:220])
print(f'hunks={hunks} removed_lines={rem} added_lines={add}')
if show:
    print('\n'.join(out))
