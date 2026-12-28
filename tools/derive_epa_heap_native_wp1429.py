"""Derive the existing verified one-unit build workflow with explicit scope checks."""
import ast
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    rows=[]
    def derive(src,dst,edits=()):
        text=(ROOT/src).read_text()
        for a,b in [('1427','1429'),('bullet-sweep','epa-heap'),('bullet_sweep','epa_heap'),
                    ('epa-heap-native-objects-v2','epa-heap-native-objects-v1'),('epa-heap-host-v2','epa-heap-host-v1')]:
            text=text.replace(a,b)
        for a,b in edits:
            assert a in text,(src,a)
            text=text.replace(a,b)
        if dst.endswith('.py'): ast.parse(text)
        p=ROOT/dst
        if p.exists(): assert p.read_bytes()==text.encode()
        else: p.write_bytes(text.encode())
        rows.append(dict(source=src,source_sha256=sha(ROOT/src),target=dst,target_sha256=sha(p)))
    derive('tools/compile_bullet_sweep_trace_wp1427.py','tools/compile_epa_heap_trace_wp1429.py',[
        ('len(selected) == 7','len(selected) == 1'),('rebuilt=7 retained=53','rebuilt=1 retained=59')])
    derive('tools/audit_bullet_sweep_trace_wp1427.py','tools/audit_epa_heap_trace_wp1429.py',[
        ('len(targets)==7','len(targets)==1'),('rebuilt_objects=7,retained_objects=53','rebuilt_objects=1,retained_objects=59'),
        ('rebuilt=7 retained=53','rebuilt=1 retained=59')])
    derive('tools/build_bullet_sweep_trace_wp1427.py','tools/build_epa_heap_trace_wp1429.py',[
        ('len(targets) == 7','len(targets) == 1'),('rebuilt_game_objects=7, retained_game_objects=53','rebuilt_game_objects=1, retained_game_objects=59'),
        ("original_archives=list(base['archives'])+[dict(original=str(bullet_archive),path=str(bullet_archive),sha256=digest(bullet_archive))]","original_archives=list(base['archives'])"),
        ("                assert next(h for n, h in members if n == name) == row['original_sha256']\n",''),
        ('parent_units=54','parent_units=60'),('rebuilt=7 retained=53','rebuilt=1 retained=59')])
    derive('tools/prepare_bullet_sweep_native_wp1427.py','tools/prepare_epa_heap_native_wp1429.py',[
        ('== (7, 53)','== (1, 59)'),('len(targets)==7','len(targets)==1'),
        ("original_archives=list(base['archives'])+[dict(original=str(bullet_archive),path=str(bullet_archive),sha256=digest(bullet_archive),replaced_members=[])]","original_archives=list(base['archives'])"),
        ('openmw-wp1426-v1-raw.elf','openmw-wp1427-v1-raw.elf'),
        ('rebuilt_game_objects=7, retained_game_objects=53','rebuilt_game_objects=1, retained_game_objects=59'),
        ("    iso = ROOT/", "    after=after.replace(b'openmw_ps3_w1427_bullet_sweep.txt',b'openmw_ps3_w1429_bullet_sweep.txt')\n    assert all(before[a:b] == after[a:b] for a,b in code)\n    from build_main_stack_wp1428 import parameters\n    parameters(raw.read_bytes(),None); parameters(after,None)\n    iso = ROOT/"),
        ('rebuilt=7 retained=53','rebuilt=1 retained=59')])
    for label in ('link','finish'):
        src=f'scripts/{label}-bullet-sweep'+('-native' if label=='finish' else '')+'-wp1427.sh'
        dst=src.replace('1427','1429').replace('bullet-sweep','epa-heap')
        s=(ROOT/src).read_text().replace('1427','1429').replace('bullet-sweep','epa-heap').replace('bullet_sweep','epa_heap')
        p=ROOT/dst
        if p.exists(): assert p.read_bytes()==s.encode()
        else: p.write_bytes(s.encode())
        rows.append(dict(source=src,source_sha256=sha(ROOT/src),target=dst,target_sha256=sha(p)))
    p=ROOT/'reports/input/wp1429-native-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1429',derivations=rows),indent=2)+'\n').encode())
if __name__=='__main__': main()
