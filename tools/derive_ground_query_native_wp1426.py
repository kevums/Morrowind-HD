"""Derive the retained native build, admitting two previously unchanged physics units."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def main():
    records=[]
    def derive(src,dst,edits):
        before=(ROOT/src).read_bytes(); text=before.decode(); changes=[]
        common=[('1425','1426'),('player-placement','ground-query'),('player_placement','ground_query')]
        for a,b in common+edits:
            count=text.count(a)
            if not count and (a,b) in common: continue
            assert count,(src,a)
            text=text.replace(a,b); changes.append(dict(old=a,new=b,count=count))
        if dst.endswith('.py'): ast.parse(text)
        p=ROOT/dst; assert not p.exists(); p.write_bytes(text.encode())
        records.append(dict(source=src,source_sha256=hashlib.sha256(before).hexdigest(),target=dst,
            target_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),changes=changes))
    derive('tools/compile_player_placement_trace_wp1425.py','tools/compile_ground_query_trace_wp1426.py',[
        ('from compile_native_world_unit_wp1317 import compiled_dependencies','from compile_native_world_unit_wp1317 import compiled_dependencies\nfrom relink_scene_heap_census_wp1313 import rule'),
        ("        assert digest((controls | applied)[row['destination']]) == row['control_sha256']", "        assert digest((controls | applied).get(row['destination'], row['original'])) == row['control_sha256']"),
        ("    lookup = {(u['build'], u['target']): u for u in units}", """    recorded = recorded_dependencies(ENGINE)
    for row in manifest['files']:
        if any(u['target']==row['target'] for u in units): continue
        target=row['target']; obj=ENGINE/target; data=recorded[target]
        assert data['valid']
        units.append(dict(build=str(ENGINE),target=target,archive=str(ENGINE/'apps/openmw/libopenmw-lib.a'),
            original_object=str(obj),original_sha256=digest(obj),candidate_object=str(obj),candidate_sha256=digest(obj),
            compile_command=rule(ENGINE,target),dependency_paths=sorted(data['paths'])))
    lookup = {(u['build'], u['target']): u for u in units}"""),
        ("    assert len(selected) == 1 and len(units) == 52\n    assert next(iter(selected))[1] == 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/worldimp.cpp.obj'", "    assert len(selected) == 3 and len(units) == 54\n    assert {key[1] for key in selected} == {row['target'] for row in manifest['files']}"),
        ("    originals = {p: digest(p) for p in saved_root}","    originals = {p: digest(p) for p in saved_root}\n    for row in manifest['files']:\n        for p in (row['destination'],str(ENGINE/row['target'])): originals[p]=digest(p)"),
        ("saved_engine = {p: Path(p).read_bytes() for p in applied}","saved_engine = {p: Path(p).read_bytes() for p in set(applied) | set(candidates)}"),
        ("                        assert deps == expected, (sorted(deps-expected), sorted(expected-deps))", """                        if role == 'control': assert deps == expected, (sorted(deps-expected), sorted(expected-deps))
                        else:
                            assert expected <= deps, sorted(expected-deps)
                            assert any(p.endswith('/StartupScriptTrace.hpp') for p in deps)
                            assert all(Path(p).suffix in {'.h','.hpp','.tcc',''} for p in deps-expected)"""),
        ("                            for p, h in hashes.items(): assert h == (digest(candidates[p]) if p in candidates else before[p]), p", """                            for p, h in hashes.items():
                                if p in before: assert h == (digest(candidates[p]) if p in candidates else before[p]), p
                                else: watch(controls.get(p,applied.get(p,p)),h)"""),
        ('rebuilt=1 retained=51','rebuilt=3 retained=51')])
    derive('tools/build_player_placement_trace_wp1425.py','tools/build_ground_query_trace_wp1426.py',[
        ('len(targets) == 1 and len(current) == 52 and current.keys() == previous.keys()',
         'len(targets) == 3 and len(current) == 54 and current.keys() == previous.keys() | targets'),
        ('rebuilt_game_objects=1, retained_game_objects=51','rebuilt_game_objects=3, retained_game_objects=51'),
        ('archives_exact=4 units=52','archives_exact=4 parent_units=52 candidate_units=54'),
        ('rebuilt=1 retained=51','rebuilt=3 retained=51')])
    derive('tools/prepare_player_placement_native_wp1425.py','tools/prepare_ground_query_native_wp1426.py',[
        ("== (1, 51)","== (3, 51)"),('len(native[\'units\']) == 52','len(native[\'units\']) == 54'),
        ("    target, = compiled['objects']\n    assert all(row == old[name] for name, row in current.items() if name != target)",
         "    targets = set(compiled['objects'])\n    assert len(targets)==3 and current.keys()==old.keys()|targets\n    assert all(row == old[name] for name, row in current.items() if name not in targets)"),
        ("assert after['ordered_members_verified'] and after['replaced_members'] == before['replaced_members']",
         "assert after['ordered_members_verified'] and set(after['replaced_members']) == set(before['replaced_members']) | {Path(t).name for t in targets if current[t]['archive']==after['original']}"),
        ("else: assert after['changed_members'] == ['worldimp.cpp.obj']", "else: assert sorted(after['changed_members']) == sorted(Path(t).name for t in targets if current[t]['archive']==after['original'])"),
        ("BASE.parent/'openmw-wp1422-v2-raw.elf'","BASE.parent/'openmw-wp1425-v1-raw.elf'"),
        ('rebuilt_game_objects=1, retained_game_objects=51','rebuilt_game_objects=3, retained_game_objects=51'),
        ('rebuilt=1 retained=51','rebuilt=3 retained=51')])
    for src,dst in [('scripts/link-player-placement-wp1425.sh','scripts/link-ground-query-wp1426.sh'),
                    ('scripts/finish-player-placement-native-wp1425.sh','scripts/finish-ground-query-native-wp1426.sh')]:
        derive(src,dst,[])
    p=ROOT/'reports/input/wp1426-native-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1426',derivations=records),indent=2)+'\n').encode())

if __name__=='__main__': main()
