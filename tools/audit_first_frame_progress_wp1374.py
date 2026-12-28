#!/usr/bin/env python3
"""Verify one-unit diagnostic build, complete retained identity, SELF and restoration."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import isolated_compile
from prepare_first_frame_progress_wp1374 import BASE, BASE_SHA, ROOT, RELATIVE, digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    checked={}

    def watch(path,expected=None):
        path=Path(path).resolve(strict=True)
        value=checked.get(str(path))
        if value is None: value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value
        return path

    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())

    baseline=read(BASE,BASE_SHA)
    old_audit=read(ROOT/'reports/renderer/wp1372-rsx-wait-native-audit-v1.json')
    assert old_audit['verification_passed'] and old_audit['native_identity_sha256']==BASE_SHA
    for path,value in old_audit['checked_files_sha256'].items(): watch(path,value)
    native=read(args.native)
    compiled=read(native['compiler_result'],native['compiler_result_sha256'])
    assert native['work_package']==compiled['work_package']=='WP-1374'
    assert native['baseline_sha256']==compiled['baseline_sha256']==BASE_SHA
    assert native['diagnostic_only'] and native['link_passed'] and not native['runtime_tested']
    assert native['rebuilt_game_objects']==1 and native['retained_game_objects']==38
    for report in (compiled,native):
        assert all(report[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
        assert not report['changed_inputs'] and not report['hardware_freeze_resolved']
        for path,value in report['watched_input_sha256'].items(): watch(path,value)
        for path,value in report['protected_original_sha256'].items(): watch(path,value)
    assert native['units']==compiled['units']
    previous={u['target']:u for u in baseline['units']}
    current={u['target']:u for u in native['units']}
    target,=compiled['objects']
    assert target.endswith('/RsxRenderDevice.cpp.obj')
    assert current.keys()==previous.keys() and len(current)==39
    assert native['selected_consumers']==[[current[target]['build'],target]]
    assert all(current[t]==previous[t] for t in current if t!=target)
    assert native['objects']==compiled['objects']
    manifest=read(native['source_manifest'],native['source_manifest_sha256'])
    source,=manifest['files']
    assert source['relative']==RELATIVE
    for role in ('control','candidate'): watch(source[role],source[role+'_sha256'])
    host=read(native['host_result'],native['host_result_sha256'])
    assert host['source_manifest_sha256']==native['source_manifest_sha256']
    assert all(host[k] for k in ('asan_ubsan_passed','actual_helpers_wait_present','wp1372_wait_regressions_passed',
        'unsignaled_fences_remain_pending','command_and_backend_progress_independent',
        'first_flip_only','trace_and_commands_bounded','source_reconstruction_passed'))
    controls={p:watch(row['path'],row['sha256']) for p,row in native['retained_root_controls'].items()}
    control_dependencies=None
    for variant in ('control','candidate'):
        row=compiled['objects'][target][variant]
        obj=watch(row['object'],row['sha256'])
        watch(str(obj)+'.d',row['dependency_file_sha256'])
        assert compiled_dependencies(obj)==set(row['dependency_sha256'])==set(previous[target]['dependency_paths'])
        assert row['compile_command']==isolated_compile(previous[target]['compile_command'],obj)
        for path,value in row['dependency_sha256'].items():
            location=Path(source['candidate']) if variant=='candidate' and path==str((ROOT/RELATIVE).resolve()) else controls.get(path,path)
            watch(location,value)
        if variant=='control':
            assert row['sha256']==previous[target]['candidate_sha256']
            control_dependencies=row['dependency_sha256']
        else:
            changed={p for p,value in row['dependency_sha256'].items() if control_dependencies[p]!=value}
            assert changed=={str((ROOT/RELATIVE).resolve())}
            assert current[target]['candidate_sha256']==row['sha256']
            assert current[target]['candidate_object']==row['object']
    for unit in current.values():
        obj=watch(unit['candidate_object'],unit['candidate_sha256'])
        watch(str(obj)+'.d',unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj)==set(unit['dependency_paths'])
    for key in ('source_identity','source_identity_sha256','engine_applied_copies',
        'retained_ui_header_manifest','retained_ui_header_manifest_sha256','sdl_archive',
        'sdl_archive_sha256','sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key]==baseline[key]
    command=list(baseline['link_command'])
    assert len(native['archives'])==len(baseline['archives'])==3
    for old,new in zip(baseline['archives'],native['archives']):
        assert new['original']==old['original'] and new['ordered_members_verified']
        assert new['member_count']==old['member_count'] and new['replaced_members']==old['replaced_members']
        unchanged=current[target]['archive']!=new['original']
        assert new['baseline_reproduced_exactly']==unchanged
        if unchanged: assert new['sha256']==old['sha256']
        replace_link_input(command,Path(old['path']),Path(new['path']))
    directory=args.native.resolve().parent
    raw=watch(directory/'openmw-wp1374-v1-raw.elf',native['raw_sha256'])
    command[command.index('-o')+1]=str(raw)
    assert command==native['link_command']
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        value,path=line.split('  ',1); watch(path,value)
    final=watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports=[json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports)==1 and imports[0]['passed'] and imports[0]['import_count_total']==585
    restoration=read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restoration['passed'] and len(restoration['files'])==39
    watch(ROOT/'scripts/build-first-frame-progress-wp1374.sh')
    watch(__file__)
    result=dict(work_package='WP-1374',verification_passed=True,diagnostic_only=True,
        native_identity=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        rebuilt_game_objects=1,retained_game_objects=38,control_reproduced_exactly=True,
        changed_dependency=RELATIVE,import_count=585,source_restored=True,
        eboot_sha256=digest(directory/'EBOOT.BIN'),files_rehashed=len(checked),
        physical_ps3_evidence=False,hardware_freeze_resolved=False,runtime_tested=False,
        production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1374_NATIVE_AUDIT_PASS rebuilt=1 retained=38 files='+str(len(checked)),flush=True)


if __name__=='__main__': main()
