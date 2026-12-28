"""What sharing script code would leave, per rule: python -B luaplan.py FILE.files ..."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
size = {}
for line in open('sizes.txt', encoding='utf-8'):
    f, own, n, t, name = line.rstrip('\n').split(' ', 4)
    key = name.lower().split('/scripts/')[-1] if '/scripts/' in name.lower() else name.lower().split('/')[-2] + '/' + name.lower().split('/')[-1]
    size.setdefault(key, (int(f), int(own), int(n), int(t)))
for path in sys.argv[1:]:
    rows = []; missing = []
    for line in open(path, encoding='utf-8'):
        b, copies, kinds, name = line.rstrip('\n').split(' ', 3)
        low = name.lower()
        key = low.split('scripts/')[-1] if low.startswith('scripts/') else '/'.join(low.split('/')[-2:])
        if key in size: rows.append((int(b), int(copies), size[key], name))
        else: missing.append((int(b), name))
    k = lambda x: '%7.0f' % (x / 1024)
    live = sum(r[0] for r in rows); text = sum(r[2][3] for r in rows); full = sum(r[2][0] for r in rows)
    one = [r for r in rows if r[1] == 1]; many = [r for r in rows if r[1] > 1]
    print(path, len(rows), 'files;', len(one), 'used once,', len(many), 'more often; not matched', len(missing), k(sum(m[0] for m in missing)), 'KiB')
    print('   now: functions %s + compiled text %s = %s KiB' % (k(live), k(text), k(live + text)))
    print('   always shared, no compiled text:           %s' % k(full))
    print('   shared when used more than once, else read again: %s (once-files live %s, full %s; often-files live %s, full %s)' % (
        k(sum(r[0] for r in one) + sum(r[2][0] for r in many)), k(sum(r[0] for r in one)), k(sum(r[2][0] for r in one)),
        k(sum(r[0] for r in many)), k(sum(r[2][0] for r in many))))
    print('   best per file: %s' % k(sum(min(r[2][0], r[0] + 0) if r[1] == 1 else min(r[2][0], r[0]) for r in rows)))
    if missing: print('   ', [m[1][:50] for m in missing][:6])
