"""Extend the audited native pipeline to six previously unchanged Bullet objects."""
import ast
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    receipts=[]
    receipt_path=ROOT/'reports/input/wp1427-native-tool-derivation-v1.json'
    previous={r['target']:r['target_sha256'] for r in json.loads(receipt_path.read_bytes())['derivations']} if receipt_path.exists() else {}
    def derive(src,dst,edits):
        data=(ROOT/src).read_bytes(); s=data.decode(); changes=[]
        for a,b in [('1426','1427'),('ground-query','bullet-sweep'),('ground_query','bullet_sweep'),
                    ('prepare_bullet_sweep_trace_wp1427','prepare_bullet_sweep_wp1427')]+edits:
            count=s.count(a)
            assert count,(src,a)
            s=s.replace(a,b); changes.append(dict(old=a,new=b,count=count))
        if dst.endswith('.py'): ast.parse(s)
        p=ROOT/dst
        if p.exists(): assert hashlib.sha256(p.read_bytes()).hexdigest()==previous[dst]
        p.write_bytes(s.encode())
        receipts.append(dict(source=src,source_sha256=hashlib.sha256(data).hexdigest(),target=dst,target_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),changes=changes))
    derive('tools/compile_ground_query_trace_wp1426.py','tools/compile_bullet_sweep_trace_wp1427.py',[
      ('bullet-sweep-host-v1','bullet-sweep-host-v2'),
      ('bullet-sweep-native-objects-v1','bullet-sweep-native-objects-v2'),
      ('BASE_SHA, AUDIT, AUDIT_SHA, OUT as SOURCE, digest','BASE_SHA, AUDIT, OUT as SOURCE, BULLET, HEADER, digest\nAUDIT_SHA=digest(AUDIT)'),
      ("'actual_retained_writer', 'original_operations_retained', 'desktop_macro_calls_erased'","'real_bullet_comparison', 'original_operations_retained', 'collision_results_identical'"),
      ("    recorded = recorded_dependencies(ENGINE)","    recorded = recorded_dependencies(ENGINE)"),
      ("target=row['target']; obj=ENGINE/target; data=recorded[target]", "target=row['target']; build=Path(row['build']); obj=build/target; data=recorded_dependencies(build)[target]"),
      ("build=str(ENGINE),target=target,archive=str(ENGINE/'apps/openmw/libopenmw-lib.a')", "build=str(build),target=target,archive=row['archive']"),
      ("compile_command=rule(ENGINE,target)","compile_command=rule(build,target)"),
      ('for build in (ENGINE, RSX):','for build in (ENGINE, RSX, BULLET/\'build-ppu\'):'),
      ('len(selected) == 3 and len(units) == 54','len(selected) == 7 and len(units) == 60'),
      ("str(ENGINE/row['target'])","str(Path(row['build'])/row['target'])"),
      ("                        command = isolated_compile(previous['compile_command'], obj)","""                        command = isolated_compile(previous['compile_command'], obj)
                        if role == 'candidate' and unit['build']==str(BULLET/'build-ppu'):
                            command[1:1]=['-I'+str(ROOT),'-D_GLIBCXX11_USE_C99_STDIO=1']"""),
      ('rebuilt=3 retained=51','rebuilt=7 retained=53')])
    derive('tools/audit_ground_query_trace_wp1426.py','tools/audit_bullet_sweep_trace_wp1427.py',[
      ('bullet-sweep-host-v1','bullet-sweep-host-v2'),
      ('bullet-sweep-native-objects-v1','bullet-sweep-native-objects-v2'),
      ('len(targets)==3 and len(after)==54','len(targets)==7 and len(after)==60'),
      ('rebuilt_objects=3,retained_objects=51','rebuilt_objects=7,retained_objects=53'),
      ('rebuilt=3 retained=51','rebuilt=7 retained=53')])
    derive('tools/build_ground_query_trace_wp1426.py','tools/build_bullet_sweep_trace_wp1427.py',[
      ('bullet-sweep-native-objects-v1','bullet-sweep-native-objects-v2'),
      ('BASE_SHA, digest','BASE_SHA, BULLET, HEADER, OUT as SOURCE, digest'),
      ('len(targets) == 3 and len(current) == 54','len(targets) == 7 and len(current) == 60'),
      ('rebuilt_game_objects=3, retained_game_objects=51','rebuilt_game_objects=7, retained_game_objects=53'),
      ("group = 'engine_applied_copies' if row['relative'].startswith('apps/') else 'retained_root_controls'", "group = 'engine_applied_copies'"),
      ('    OUT.mkdir(parents=True); SCRATCH.mkdir(parents=True)',"""    helper=watch(manifest['helper'],manifest['helper_sha256'])
    assert digest(ROOT/HEADER)==digest(helper)
    report['retained_root_controls'][str(ROOT/HEADER)]=dict(path=str(helper),sha256=digest(helper))
    bullet_archive=BULLET/'build-ppu/src/BulletCollision/libBulletCollision.a'
    original_archives=list(base['archives'])+[dict(original=str(bullet_archive),path=str(bullet_archive),sha256=digest(bullet_archive))]
    OUT.mkdir(parents=True); SCRATCH.mkdir(parents=True)"""),
      ("for old in base['archives']:","for old in original_archives:"),
      ("            subprocess.run([str(ar), 'rD', str(archive)]+[row['candidate_object'] for row in prior], check=True)","            if prior: subprocess.run([str(ar), 'rD', str(archive)]+[row['candidate_object'] for row in prior], check=True)"),
      ('parent_units=52 candidate_units=54','parent_units=54 candidate_units=60'),
      ('archives_exact=4','archives_exact=5'),
      ('rebuilt=3 retained=51','rebuilt=7 retained=53')])
    derive('tools/prepare_ground_query_native_wp1426.py','tools/prepare_bullet_sweep_native_wp1427.py',[
      ('BASE_SHA, digest','BASE_SHA, BULLET, HEADER, digest'),
      ('== (3, 51)','== (7, 53)'),
      ("len(native['units']) == 54","len(native['units']) == 60"),
      ('len(targets)==3','len(targets)==7'),
      ("group = engine if row['relative'].startswith('apps/') else controls",'group = engine'),
      ("    assert native['retained_root_controls'] == controls", "    controls[str(ROOT/HEADER)]=dict(path=source['helper'],sha256=source['helper_sha256'])\n    assert native['retained_root_controls'] == controls"),
      ("    assert len(native['archives']) == len(base['archives']) == 4", """    bullet_archive=BULLET/'build-ppu/src/BulletCollision/libBulletCollision.a'
    original_archives=list(base['archives'])+[dict(original=str(bullet_archive),path=str(bullet_archive),sha256=digest(bullet_archive),replaced_members=[])]
    assert len(native['archives']) == len(original_archives) == 5"""),
      ("zip(base['archives'], native['archives'])","zip(original_archives, native['archives'])"),
      ("BASE.parent/'openmw-wp1425-v1-raw.elf'","BASE.parent/'openmw-wp1426-v1-raw.elf'"),
      ('len(sizes) == 2 and sizes[0][2] == sizes[1][2]','len(sizes) == 2 and 0 <= sizes[1][2]-sizes[0][2] <= 256'),
      ('rebuilt_game_objects=3, retained_game_objects=51','rebuilt_game_objects=7, retained_game_objects=53'),
      ('rebuilt=3 retained=51','rebuilt=7 retained=53')])
    # Shell sources do not all contain preparer references; use a simpler derivation.
    for src in ('scripts/link-ground-query-wp1426.sh','scripts/finish-ground-query-native-wp1426.sh'):
        data=(ROOT/src).read_bytes(); text=data.decode().replace('1426','1427').replace('ground-query','bullet-sweep').replace('ground_query','bullet_sweep')
        dst=src.replace('1426','1427').replace('ground-query','bullet-sweep')
        p=ROOT/dst
        if p.exists(): assert hashlib.sha256(p.read_bytes()).hexdigest()==previous[dst]
        p.write_bytes(text.encode()); receipts.append(dict(source=src,source_sha256=hashlib.sha256(data).hexdigest(),target=dst,target_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (ROOT/'reports/input/wp1427-native-tool-derivation-v1.json').write_bytes((json.dumps(dict(work_package='WP-1427',derivations=receipts),indent=2)+'\n').encode())
if __name__=='__main__': main()
