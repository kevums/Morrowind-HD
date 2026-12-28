"""Retain native validation and fixed-length boot isolation for WP1412."""
import json
from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace


def main():
    rows=[]
    def emit(source,name,text):
        p=ROOT/name; assert not p.exists(),p; p.write_bytes(text.encode())
        rows.append(dict(path=str(p),sha256=digest(p),source=str(source),source_sha256=digest(source)))
    p=ROOT/'tools/audit_cell_load_trace_wp1402.py'
    s=p.read_text().replace('1402','1412').replace('cell_load_trace','startup_scripts').replace('cell-load-trace','startup-scripts')
    s=s.replace('(1,44)','(2,44)').replace('rebuilt_game_objects=1','rebuilt_game_objects=2').replace('bounded_first_interior_trace','bounded_startup_trace')
    s=replace(s,'    assert set(old)==set(new) and len(new)==45',
        "    assert set(new)-set(old)=={TARGETS[1]} and set(old)<set(new) and len(new)==46\n    references={u['target']:u for u in control['units']}")
    s=s.replace("old[t]['candidate_sha256']","references[t]['candidate_sha256']").replace("old[t]['compile_command']","references[t]['compile_command']")
    s=replace(s,"    for line in watch(directory/'SHA256SUMS').read_text().splitlines():",'''    shared=[s for s in symbols if s.split(maxsplit=2)[-1]=='OpenMWPS3::Diagnostic::startupScriptTrace()::trace']
    assert len(shared)==1 and shared[0].split()[1]!='U'
    assert native['shared_startup_trace_verified'] and shared[0]==native['shared_startup_trace_symbol']
    added=references[TARGETS[1]]
    assert added['original_unmodified_archive_consumer']
    assert added['original_sha256']==added['candidate_sha256']
    assert [h for n,h in archive_members(watch(added['archive'])) if n==Path(added['original_object']).name]==[added['original_sha256']]
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():''')
    s=s.replace("bounded_cell_load_diagnostics=True,", "bounded_startup_diagnostics=True,cell_load_diagnostics_retained=True,shared_startup_trace_verified=True,")
    s=s.replace("ROOT/'tools/derive_startup_scripts_tools_wp1412.py'", "ROOT/'tools/derive_startup_scripts_wp1412.py',ROOT/'tools/derive_startup_scripts_audit_wp1412.py'")
    s=s.replace('wp1412-startup-scripts-nativepack-v1','wp1412-startup-scripts-nativepack-v2')
    emit(p,'tools/audit_startup_scripts_wp1412.py',s)
    p=ROOT/'tools/isolate_leaf_uniform_batch_wp1408.py'
    s=p.read_text().replace('1408','1412').replace('leaf_uniform_batch','startup_scripts').replace('leaf-uniform-batch','startup-scripts')
    s=s.replace('from compile_startup_scripts_v2_wp1412 import ROOT, digest', 'from prepare_startup_scripts_wp1412 import ROOT, digest')
    s=s.replace("'w1402_cell_load_trace')", "'w1402_cell_load_trace','w1412_startup_scripts')")
    s=s.replace('diagnostic_only=False','diagnostic_only=True')
    s=s.replace('wp1412-startup-scripts-nativepack-v1','wp1412-startup-scripts-nativepack-v2')
    emit(p,'tools/isolate_startup_scripts_wp1412.py',s)
    p=ROOT/'reports/input/wp1412-audit-tool-derivation-v1.json'; assert not p.exists()
    p.write_bytes((json.dumps(dict(work_package='WP-1412',tools=rows,deriver_sha256=digest(__file__)),indent=2)+'\n').encode())
    print('WP1412_AUDIT_TOOLS_DERIVED count=2')


if __name__=='__main__': main()
