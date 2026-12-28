#!/usr/bin/env python3
"""Audit the three traced units, 38 retained units, shared state and native image."""
import argparse
import json
from pathlib import Path
import subprocess
from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from prepare_stereo_clear_trace_wp1378 import BASE,BASE_SHA,ROOT,HEADER,INCLUDE,CAPTURE,digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();assert not args.output.exists();checked={}
    def watch(p,expected=None):
        p=Path(p).resolve(strict=True);h=checked.get(str(p))
        if h is None:h=digest(p)
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h;return p
    def read(p,expected=None):return json.loads(watch(p,expected).read_bytes())
    base=read(BASE,BASE_SHA)
    audit=read(ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    for p,h in audit['checked_files_sha256'].items():watch(p,h)
    native=read(args.native);compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert native['work_package']==compiled['work_package']=='WP-1378'
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['link_passed'] and native['diagnostic_only'] and not native['runtime_tested']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(3,38)
    for r in (native,compiled):
        assert all(r[k] for k in ('original_consumers_reproduced','all_consumers_compiled',
            'source_restored','new_header_originally_absent','new_header_removed','inputs_unchanged'))
        assert not r['changed_inputs'] and not r['hardware_freeze_resolved']
        for p,h in r['watched_input_sha256'].items():watch(p,h)
        for p,h in r['protected_original_sha256'].items():watch(p,h)
    assert not (ROOT/HEADER).exists()
    assert native['units']==compiled['units'] and native['objects']==compiled['objects']
    old={u['target']:u for u in base['units']};new={u['target']:u for u in native['units']}
    targets=set(compiled['objects'])
    assert len(new)==len(old)==41 and new.keys()==old.keys()
    assert {Path(t).name for t in targets}=={
        'RsxRenderDevice.cpp.obj','RsxNativeWorldBackend.cpp.obj','LegacyGlRsxCommandSink.cpp.obj'}
    assert all(new[t]==old[t] for t in new if t not in targets)
    assert {tuple(r) for r in compiled['selected_consumers']}=={(new[t]['build'],t) for t in targets}
    m=read(native['source_manifest'],native['source_manifest_sha256'])
    candidates={};controls={p:watch(r['path'],r['sha256']) for p,r in compiled['retained_root_controls'].items()}
    for row in m['files']:
        a=watch(row['control'],row['control_sha256']);b=watch(row['candidate'],row['candidate_sha256'])
        assert b.read_text().replace(INCLUDE,'').replace(CAPTURE,'')==a.read_text()
        assert controls[str(ROOT/row['relative'])]==a
        candidates[str(ROOT/row['relative'])]=b
    header=m['new_header'];assert header['relative']==HEADER
    candidates[str(ROOT/HEADER)]=watch(header['candidate'],header['candidate_sha256'])
    host=read(native['host_result'],native['host_result_sha256'])
    assert host['source_manifest_sha256']==native['source_manifest_sha256']
    for k in ('asan_ubsan_passed','source_reconstruction_passed','rsx_commands_forwarded',
        'shared_state_across_translation_units','trace_bounded','errno_preserved',
        'no_file_before_world_draws','failed_first_open_preserves_old_file',
        'failed_append_and_flush_stop_trace','context_changes_discard_old_raster'):assert host[k]
    for target in targets:
        for role in ('control','candidate'):
            r=compiled['objects'][target][role];obj=watch(r['object'],r['sha256'])
            watch(str(obj)+'.d',r['dependency_file_sha256'])
            deps=compiled_dependencies(obj);assert deps==set(r['dependency_sha256'])
            assert r['compile_command']==isolated_compile(old[target]['compile_command'],obj)
            before=set(old[target]['dependency_paths'])
            if role=='control':
                assert deps==before and r['sha256']==old[target]['candidate_sha256']
            else:
                assert before<deps and str(ROOT/HEADER) in deps
                assert sorted(deps-before)==r['added_dependencies']
                assert all(not p.startswith(str(ROOT)+'/') or p==str(ROOT/HEADER) for p in deps-before)
                previous=compiled['objects'][target]['control']['dependency_sha256']
                assert {p for p,h in previous.items() if r['dependency_sha256'][p]!=h}=={
                    p for p in previous if p in candidates}
                assert new[target]['candidate_object']==str(obj) and new[target]['candidate_sha256']==r['sha256']
            for p,h in r['dependency_sha256'].items():
                source=candidates[p] if role=='candidate' and p in candidates else controls.get(p,p)
                watch(source,h)
    expected_controls=dict(compiled['retained_root_controls'])
    for p,source in candidates.items():expected_controls[p]=dict(path=str(source),sha256=digest(source))
    assert native['retained_root_controls']==expected_controls
    for unit in new.values():
        obj=watch(unit['candidate_object'],unit['candidate_sha256'])
        watch(str(obj)+'.d',unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(unit['dependency_paths'])
    for key in ('source_identity','source_identity_sha256','engine_applied_copies',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256','sdl_archive',
        'sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==base[key]
    assert len(native['archives'])==len(base['archives'])==3
    command=list(base['link_command'])
    for before,after in zip(base['archives'],native['archives']):
        assert before['original']==after['original'] and after['ordered_members_verified']
        assert before['member_count']==after['member_count'] and before['replaced_members']==after['replaced_members']
        unchanged=all(new[t]['archive']!=after['original'] for t in targets)
        assert after['baseline_reproduced_exactly']==unchanged
        if unchanged:assert before['sha256']==after['sha256']
        replace_link_input(command,Path(before['path']),Path(after['path']))
    directory=args.native.resolve().parent
    raw=watch(directory/'openmw-wp1378-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw);assert command==native['link_command']
    symbols=subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')),'-C',str(raw)],text=True).splitlines()
    suffix='OpenMWPS3::Diagnostic::StereoClearTrace::state()::value'
    found=[s for s in symbols if s.endswith(suffix) and not 'guard variable for ' in s]
    assert found==[native['shared_trace_symbol']] and found[0].split()[1]!='U'
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1);watch(p,h)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(s) for s in final.splitlines() if s.startswith('{') and 'import_count_total' in s]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restored=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files'])==39
    watch(ROOT/'scripts/link-stereo-clear-trace-wp1378.sh');watch(__file__)
    result=dict(work_package='WP-1378',verification_passed=True,diagnostic_only=True,
        native_identity=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        rebuilt_game_objects=3,retained_game_objects=38,controls_reproduced_exactly=True,
        original_rsx_call_sites_preserved=True,shared_trace_state_verified=True,
        import_count=585,source_restored=True,new_header_removed=True,
        eboot_sha256=digest(directory/'EBOOT.BIN'),linked_sha256=digest(directory/'openmw-wp1378-v1-linked.elf'),
        files_rehashed=len(checked),runtime_tested=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False,
        hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1378_NATIVE_AUDIT_PASS rebuilt=3 retained=38 files='+str(len(checked)),flush=True)


if __name__=='__main__':main()
