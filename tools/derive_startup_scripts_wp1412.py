"""Derive the native workflow, adding one original archive consumer explicitly."""
import json
from pathlib import Path
from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace


def main():
    rows=[]
    def emit(name,text,source):
        p=ROOT/name; assert not p.exists(),p
        p.write_bytes(text.encode())
        rows.append(dict(path=str(p),sha256=digest(p),source=str(source),source_sha256=digest(source)))
    def template(name):
        p=ROOT/name
        return p,p.read_text().replace('1402','1412').replace('cell_load_trace','startup_scripts').replace('cell-load-trace','startup-scripts').replace('bounded_first_interior_trace','bounded_startup_trace')

    p,s=template('tools/control_cell_load_trace_wp1402.py')
    s=s.replace('from compile_native_world_unit_wp1317 import compiled_dependencies',
        'from compile_native_world_unit_wp1317 import compiled_dependencies\nfrom relink_scene_heap_census_wp1313 import rule\nfrom reproduce_native_link_wp1316 import archive_members')
    s=replace(s,'    assert len(units) == 1','''    assert len(units) == 1
    target = TARGETS[1]
    assert target not in {u['target'] for u in base['units']}
    original = watch(ENGINE/target)
    archive = watch(ENGINE/'apps/openmw/libopenmw-lib.a')
    assert str(archive) in {a['original'] for a in base['archives']}
    assert [h for n,h in archive_members(archive) if n==original.name] == [digest(original)]
    command = rule(ENGINE,target)
    assert command[command.index('-o')+1] == target
    raw = subprocess.check_output(['ninja','-C',str(ENGINE),'-t','deps',target],text=True).splitlines()
    assert raw[0].startswith(target+': #deps ') and '(VALID)' in raw[0]
    paths = sorted({str(Path(line.strip()).resolve()) for line in raw[1:] if line.startswith('    ')})
    assert str(SOURCE/RELATIVES[1]) in paths
    units.append(dict(build=str(ENGINE),target=target,archive=str(archive),
        original_object=str(original),original_sha256=digest(original),candidate_object=str(original),
        candidate_sha256=digest(original),compile_command=command,dependency_paths=paths,
        original_unmodified_archive_consumer=True))''')
    s=replace(s,"        watch(str(obj)+'.d', u['generated_dependencies_sha256'])\n        assert compiled_dependencies(obj) == set(u['dependency_paths'])", "        if not u.get('original_unmodified_archive_consumer'):\n            watch(str(obj)+'.d', u['generated_dependencies_sha256'])\n            assert compiled_dependencies(obj) == set(u['dependency_paths'])")
    s=s.replace('count=1 restored=1','count=2 restored=1')
    emit('tools/control_startup_scripts_wp1412.py',s,p)

    p,s=template('tools/compile_cell_load_trace_wp1402.py')
    s=replace(s,"    assert len(units)==45", "    assert len(units)==45\n    added=[u for u in control['units'] if u['target'] not in {x['target'] for x in units}]\n    assert len(added)==1 and added[0]['target']==TARGETS[1]\n    units.extend(copy.deepcopy(added))")
    s=s.replace('assert len(selected)==1','assert len(selected)==2').replace('rebuilt_game_objects=1','rebuilt_game_objects=2').replace('consumers=1','consumers=2')
    emit('tools/compile_startup_scripts_wp1412.py',s,p)

    p,s=template('tools/build_cell_load_trace_wp1402.py')
    s=s.replace('assert len(targets) == 1 and len(current) == 45 and len(previous) == 45',
        'assert len(targets) == 2 and len(current) == 46 and len(previous) == 45')
    s=s.replace('assert set(current) == set(previous)',"assert set(current)-set(previous) == {TARGETS[1]} and set(previous) < set(current)")
    s=s.replace('rebuilt=1 retained=44','rebuilt=2 retained=44').replace('diagnostic_only=False','diagnostic_only=True')
    s=replace(s,"        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS'",'''        startup = [s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::Diagnostic::startupScriptTrace()::trace']
        assert len(startup)==1 and startup[0].split()[1]!='U', startup
        report.update(shared_startup_trace_verified=True, shared_startup_trace_symbol=startup[0])
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS' ''').replace("SHA256SUMS' ,", "SHA256SUMS',")
    emit('tools/build_startup_scripts_wp1412.py',s,p)
    p,s=template('scripts/link-cell-load-trace-wp1402.sh')
    s=s.replace('wp1412-startup-scripts-nativepack-v1','wp1412-startup-scripts-nativepack-v2').replace('wp1412-startup-scripts-link-v1','wp1412-startup-scripts-link-v2')
    emit('scripts/link-startup-scripts-wp1412.sh',s,p)

    report=ROOT/'reports/input/wp1412-native-tool-derivation-v1.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1412',tools=rows,deriver_sha256=digest(__file__)),indent=2)+'\n').encode())
    print('WP1412_TOOLS_DERIVED count='+str(len(rows)))


if __name__=='__main__': main()
