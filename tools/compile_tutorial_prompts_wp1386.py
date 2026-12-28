#!/usr/bin/env python3
"""Reproduce the shipped controller object and compile the tested correction."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from prepare_tutorial_prompts_wp1386 import ROOT, SOURCE, BASE, BASE_SHA, RELATIVE, digest
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve(); assert not out.exists()
    checked = {}
    def watch(path, expected=None):
        p = Path(path).resolve(strict=True); value = digest(p)
        assert expected is None or value == expected, str(p)
        assert str(p) not in checked or checked[str(p)] == value, str(p)
        checked[str(p)] = value
        return p
    def read(path, expected=None): return json.loads(watch(path,expected).read_bytes())
    base = read(BASE, BASE_SHA)
    audit = read(ROOT/'reports/renderer/wp1383-controller-release-native-audit-v1.json',
                 'c8ef821fe1147ba3f65a3fb64e02feec01b74310c8aa4aa71d5c6f14caae77b5')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    manifest_path = args.source_root.resolve()/'source-manifest.json'
    manifest = read(manifest_path)
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['relative'] == RELATIVE
    for role in ('original','control','candidate'): watch(manifest[role],manifest[role+'_sha256'])
    watch(manifest['preparer'],manifest['preparer_sha256'])
    host = read(args.host_result)
    assert host['source_manifest_sha256'] == digest(manifest_path)
    assert all(host[k] for k in ('host_tests_passed','actual_message_dispatch_body',
                                 'asan_ubsan_passed','desktop_unchanged'))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    target = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwscript/interpretercontext.cpp.obj'
    assert len(base['units']) == 43 and all(u['target'] != target for u in base['units'])
    source = SOURCE/RELATIVE
    original = watch(ENGINE/target)
    archive = ENGINE/'apps/openmw/libopenmw-lib.a'
    watch(archive,audit['checked_files_sha256'][str(archive)])
    member_hashes = [h for name,h in archive_members(archive) if name == original.name]
    assert member_hashes == [digest(original)]
    archive_row = next(r for r in base['archives'] if r['original'] == str(archive))
    assert original.name not in archive_row['replaced_members'] and archive_row['ordered_members_verified']
    lines = subprocess.check_output(['ninja','-C',str(ENGINE),'-t','deps',target],text=True).splitlines()
    assert lines[0].startswith(target+': #deps ') and '(VALID)' in lines[0]
    deps = {str(Path(line.strip()).resolve()) for line in lines[1:] if line.startswith('    ')}
    assert str(source) in deps
    controls = {p:watch(r['path'],r['sha256']) for p,r in base['retained_root_controls'].items()}
    source_identity = read(base['source_identity'],base['source_identity_sha256'])
    controls.update({str(SOURCE/p):watch(r['production'],r['production_sha256'])
                     for p,r in source_identity['files'].items()})
    controls.update({p:watch(r['path'],r['sha256']) for p,r in base['engine_applied_copies'].items()})
    # This consumer was not one of WP1383's substituted objects. Its source must
    # be exactly the control inspected by the host regression test.
    assert digest(controls.get(str(source),source)) == manifest['control_sha256']
    controls[str(source)] = Path(manifest['control'])
    applied = {p:s for p,s in controls.items() if p in deps}
    saved = {p:Path(p).read_bytes() for p in applied}
    protected = {p:digest(watch(p)) for p in saved}
    dependency_sha = {p:digest(watch(controls.get(p,p))) for p in sorted(deps)}
    additional = str(SOURCE/'apps/openmw/mwinput/actions.hpp')
    additional_hash = digest(watch(additional))
    command = rule(ENGINE,target)
    for name in ('build.ninja','.ninja_deps','.ninja_log'): watch(ENGINE/name)
    watch(__file__)
    unit = dict(build=str(ENGINE),target=target,archive=str(archive),original_object=str(original),
        original_sha256=digest(original),candidate_object=str(original),candidate_sha256=digest(original),
        compile_command=command,dependency_paths=sorted(deps))
    units = copy.deepcopy(base['units']) + [unit]
    out.mkdir(parents=True)
    report = dict(work_package='WP-1386',baseline=str(BASE),baseline_sha256=BASE_SHA,
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_result=str(args.host_result.resolve()),host_result_sha256=digest(args.host_result),
        units=units,selected_consumers=[[str(ENGINE),target]],objects={},
        original_consumers_reproduced=False,all_consumers_compiled=False,source_restored=False,
        inputs_unchanged=False,changed_inputs=[],protected_original_sha256=protected,
        restored_dependency_sources={p:dict(path=str(s),sha256=digest(s)) for p,s in applied.items()},
        control_archive_member_sha256=member_hashes[0],unchanged_member_in_shipped_archive=True,
        rebuilt_game_objects=1,retained_game_objects=43,link_passed=False,runtime_tested=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False,hardware_package_promoted=False)
    def save(): (out/'compiler-result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        for p,s in applied.items(): shutil.copyfile(s,p)
        for variant in ('control','candidate'):
            shutil.copyfile(manifest[variant],source)
            obj = out/variant/original.name; obj.parent.mkdir()
            compile_command = isolated_compile(command,obj)
            print('WP1386_COMPILE_BEGIN variant='+variant,flush=True)
            subprocess.run(compile_command,cwd=ENGINE,env=sdk_environment(compile_command),check=True)
            expected_deps = deps | ({additional} if variant == 'candidate' else set())
            assert compiled_dependencies(obj) == expected_deps
            hashes = {p:digest(p) for p in sorted(expected_deps)}
            if additional in hashes: assert hashes[additional] == additional_hash
            for p,h in dependency_sha.items():
                assert hashes[p] == (manifest[variant+'_sha256'] if p==str(source) else h),p
            report['objects'].setdefault(target,{})[variant] = dict(object=str(obj),sha256=digest(obj),
                compile_command=compile_command,dependency_sha256=hashes,dependency_file_sha256=digest(str(obj)+'.d'))
            if variant=='control':
                assert digest(obj)==digest(original),'Original controller consumer does not reproduce'
                report['original_consumers_reproduced']=True
            else:
                assert digest(obj)!=digest(original)
                unit['dependency_paths'] = sorted(expected_deps)
                unit.update(candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=compile_command,
                            generated_dependencies_sha256=digest(str(obj)+'.d'))
                report['all_consumers_compiled']=True
            save()
            print('WP1386_COMPILE_PASS variant='+variant,flush=True)
    except BaseException as error:
        report['error']=repr(error)
        raise
    finally:
        for p,raw in saved.items(): Path(p).write_bytes(raw)
        report['source_restored']=all(digest(p)==h for p,h in protected.items())
        report['changed_inputs']=[p for p,h in checked.items() if digest(p)!=h]
        report['inputs_unchanged']=not report['changed_inputs']
        report['watched_input_sha256']=checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1386_NATIVE_PASS control_exact=1 rebuilt=1 retained=43 source_restored=1',flush=True)


if __name__ == '__main__': main()
