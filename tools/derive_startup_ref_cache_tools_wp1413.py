"""Extend the retained native workflow for two additional original consumers."""
import json
from prepare_map_save_memory_wp1395 import ROOT,digest
from prepare_save_preview_wp1391 import replace


def main():
    rows=[]
    def template(name):
        p=ROOT/name
        s=p.read_text().replace('1412','1413').replace('startup_scripts','startup_ref_cache').replace('startup-scripts','startup-ref-cache')
        s=s.replace("relative.startswith('apps/')","relative.startswith(('apps/','components/'))")
        s=s.replace("row['relative'].startswith('apps/')","row['relative'].startswith(('apps/','components/'))")
        return p,s
    def emit(source,name,s):
        p=ROOT/name;assert not p.exists();p.write_bytes(s.encode())
        rows.append(dict(path=str(p),sha256=digest(p),source=str(source),source_sha256=digest(source)))
    p,s=template('tools/control_startup_scripts_wp1412.py')
    a=s.index('    target = TARGETS[1]'); b=s.index('    controls =',a)
    block=s[a:b].replace('    target = TARGETS[1]\n','').replace("ENGINE/'apps/openmw/libopenmw-lib.a'",'ENGINE/archive_name').replace('SOURCE/RELATIVES[1]','SOURCE/relative')
    s=s[:a]+"    for target,relative,archive_name in zip(TARGETS[1:],RELATIVES[1:],('apps/openmw/libopenmw-lib.a','components/libcomponents.a')):\n"+''.join('    '+line if line.strip() else line for line in block.splitlines(True))+s[b:]
    s=s.replace('count=2 restored=1','count=3 restored=1')
    s=s.replace("assert [h for n,h in archive_members(archive) if n==original.name] == [digest(original)]", "assert archive_members(archive).count((original.name,digest(original))) == 1")
    emit(p,'tools/control_startup_ref_cache_wp1413.py',s)
    p,s=template('tools/compile_startup_scripts_wp1412.py')
    s=s.replace('assert len(units)==45','assert len(units)==46')
    s=s.replace("assert len(added)==1 and added[0]['target']==TARGETS[1]", "assert len(added)==2 and {u['target'] for u in added}==set(TARGETS[1:])")
    s=s.replace('assert len(selected)==2','assert len(selected)==3').replace('rebuilt_game_objects=2,retained_game_objects=44','rebuilt_game_objects=3,retained_game_objects=45').replace('consumers=2','consumers=3')
    s=s.replace('actual_trace_writer_tested','cache_contract_tested').replace('original_operations_retained','fallback_lookup_preserved').replace('bounded_startup_trace','bounded_startup_cache')
    emit(p,'tools/compile_startup_ref_cache_wp1413.py',s)
    p,s=template('tools/build_startup_scripts_wp1412.py')
    s=s.replace('len(targets) == 2 and len(current) == 46 and len(previous) == 45','len(targets) == 3 and len(current) == 48 and len(previous) == 46')
    s=s.replace('{TARGETS[1]}','set(TARGETS[1:])').replace('rebuilt=2 retained=44','rebuilt=3 retained=45')
    s=replace(s,"        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS'",'''        cache = [s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::World::startupReferenceCache()::cache']
        assert len(cache)==1 and cache[0].split()[1]!='U', cache
        report.update(shared_reference_cache_verified=True,shared_reference_cache_symbol=cache[0])
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS' ''').replace("SHA256SUMS' ,","SHA256SUMS',")
    s=s.replace("assert [h for n, h in members if n == name] == [u['original_sha256']]", "assert members.count((name,u['original_sha256']))==1\n                assert next(h for n,h in members if n==name)==u['original_sha256'], 'Replacement must target the first matching archive member'")
    s=s.replace("if n in replacements else h", "if n in replacements and h==replacements[n]['original_sha256'] else h")
    emit(p,'tools/build_startup_ref_cache_wp1413.py',s)
    p,s=template('scripts/link-startup-scripts-wp1412.sh')
    s=s.replace('nativepack-v2','nativepack-v1').replace('link-v2','link-v1')
    emit(p,'scripts/link-startup-ref-cache-wp1413.sh',s)
    p,s=template('tools/audit_startup_scripts_wp1412.py')
    s=s.replace('(2,44)','(3,45)').replace('rebuilt_game_objects=2,retained_game_objects=44','rebuilt_game_objects=3,retained_game_objects=45')
    s=s.replace('{TARGETS[1]}','set(TARGETS[1:])').replace('len(new)==46','len(new)==48').replace('nativepack-v2','nativepack-v1')
    s=s.replace('actual_trace_writer_tested','cache_contract_tested').replace('original_operations_retained','fallback_lookup_preserved').replace('bounded_startup_trace','bounded_startup_cache')
    a=s.index('    added=references[TARGETS[1]]');b=s.index('    for line in watch',a)
    s=s[:a]+'''    for t in TARGETS[1:]:
        added=references[t]
        assert added['original_unmodified_archive_consumer']
        assert added['original_sha256']==added['candidate_sha256']
        assert [h for n,h in archive_members(watch(added['archive'])) if n==Path(added['original_object']).name]==[added['original_sha256']]
    caches=[s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::World::startupReferenceCache()::cache']
    assert len(caches)==1 and caches[0].split()[1]!='U' and native['shared_reference_cache_verified']
    assert caches[0]==native['shared_reference_cache_symbol']
'''+s[b:]
    s=s.replace("ROOT/'tools/derive_startup_ref_cache_audit_wp1413.py',",'')
    s=s.replace("ROOT/'tools/derive_startup_ref_cache_wp1413.py'","ROOT/'tools/derive_startup_ref_cache_tools_wp1413.py'")
    s=s.replace('shared_startup_trace_verified=True,','shared_startup_trace_verified=True,shared_reference_cache_verified=True,')
    s=s.replace("assert [h for n,h in members if n==Path(u['original_object']).name]==[u['original_sha256']]", "assert members.count((Path(u['original_object']).name,u['original_sha256']))==1\n            assert next(h for n,h in members if n==Path(u['original_object']).name)==u['original_sha256']")
    s=s.replace("assert [h for n,h in archive_members(watch(added['archive'])) if n==Path(added['original_object']).name]==[added['original_sha256']]", "assert archive_members(watch(added['archive'])).count((Path(added['original_object']).name,added['original_sha256']))==1")
    emit(p,'tools/audit_startup_ref_cache_wp1413.py',s)
    p,s=template('tools/isolate_startup_scripts_wp1412.py')
    s=s.replace('nativepack-v2','nativepack-v1')
    s=s.replace("'w1413_startup_ref_cache')","'w1412_startup_scripts','w1413_reference_cache')")
    emit(p,'tools/isolate_startup_ref_cache_wp1413.py',s)
    p,s=template('scripts/isolate-startup-scripts-wp1412.sh')
    emit(p,'scripts/isolate-startup-ref-cache-wp1413.sh',s)
    p=ROOT/'reports/input/wp1413-native-tool-derivation-v1.json';assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1413',tools=rows,deriver_sha256=digest(__file__)),indent=2)+'\n').encode())
    print('WP1413_NATIVE_TOOLS_DERIVED count='+str(len(rows)))


if __name__=='__main__':main()
