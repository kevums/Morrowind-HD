#!/usr/bin/env python3
"""Add the reproduced window consumer to the complete WP1331 native game."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import baseline_and_link
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1331-empty-hand-nativepack-v1/candidate-identity.json'
BASELINE_SHA = 'be2b0974727f488aef095ba37dfcda7bd445c4f8d7fca459017bb92f965a380e'
CONTROL = ROOT / 'artifacts/diagnostics/wp1332-window-engine-control-v1/engine-control.json'
CONTROL_SHA = 'f80f15f98b9eb0bc4190ddadf625b4f231840791f7527b740c728b2b4e42abec'
PATCH = ROOT / 'overlays/openmw-0.51.0/wp1332-ps3-native-window-resolution.patch'
ENGINE_NAME = 'apps/openmw/engine.cpp'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    verify({str(BASELINE):BASELINE_SHA,str(CONTROL):CONTROL_SHA})
    baseline, control = [json.loads(p.read_bytes()) for p in (BASELINE,CONTROL)]
    assert len(baseline['units']) == 31 and baseline['link_passed'] and baseline['source_restored']
    assert all(control[k] for k in ('passed','inputs_unchanged','source_restored'))
    assert control['unit']['reproduced_exactly']
    source = EngineSourceTransaction(baseline['source_identity'])
    assert digest(source.path) == baseline['source_identity_sha256'] == control['source_identity_sha256']
    engine = source.source / ENGINE_NAME
    engine_original_sha = control['expected_dependency_sha256'][str(engine)]
    verify({str(engine):engine_original_sha,**control['verified_inputs_sha256']})
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    for p,h in control['expected_dependency_sha256'].items():
        if p in expected and expected[p] != h: raise RuntimeError('Incoherent shared engine dependency: '+p)
        expected[p] = h
    units = copy.deepcopy(baseline['units'])
    u = control['unit']
    assert not any(v['target'] == u['target'] for v in units)
    control_obj = Path(u['control_object'])
    verify({str(control_obj):u['control_sha256'],str(control_obj)+'.d':u['dependency_file_sha256']})
    assert compiled_dependencies(control_obj) == set(u['dependency_paths'])
    _, link, watched = baseline_and_link()
    watched.update(source.identity['input_sha256'])
    applied = {str(source.source/name):dict(path=row['production'],sha256=row['production_sha256'])
               for name,row in source.files.items()}
    applied.update(baseline['engine_applied_copies'])
    for p,h in expected.items():
        if p in applied:
            assert applied[p]['sha256'] == h
            watched[applied[p]['path']] = h
        else: watched[p] = h
    for v in units:
        obj = Path(v['candidate_object'])
        watched.update({str(obj):v['candidate_sha256'],str(obj)+'.d':v['generated_dependencies_sha256'],
                        v['original_object']:v['original_sha256']})
        assert compiled_dependencies(obj) == set(v['dependency_paths'])
        assert isolated_compile(rule(Path(v['build']),v['target']),obj) == v['compile_command']
    watched.update({str(BASELINE):BASELINE_SHA,str(CONTROL):CONTROL_SHA,str(PATCH):digest(PATCH),
        str(control_obj):u['control_sha256'],str(control_obj)+'.d':u['dependency_file_sha256'],
        str(BASELINE.parent/'openmw-wp1331-v1-raw.elf'):baseline['raw_sha256'],
        str(Path(__file__).resolve()):digest(Path(__file__).resolve())})
    verify(watched)
    output.mkdir(parents=True)
    original_copy = output / 'engine-original.cpp'
    shutil.copyfile(engine,original_copy)
    tree = output/'engine-applied'
    candidate_source = tree/ENGINE_NAME
    candidate_source.parent.mkdir(parents=True)
    shutil.copyfile(engine,candidate_source)
    subprocess.run(['git','-C',str(tree),'init','-q'],check=True)
    apply = ['git','-C',str(tree),'-c','core.autocrlf=false','apply']
    subprocess.run(apply+['--check',str(PATCH)],check=True)
    subprocess.run(apply+[str(PATCH)],check=True)
    engine_candidate_sha = digest(candidate_source)
    assert engine_candidate_sha != engine_original_sha
    expected[str(engine)] = engine_candidate_sha
    engine_applied = dict(baseline['engine_applied_copies'])
    engine_applied[str(engine)] = dict(path=str(candidate_source),sha256=engine_candidate_sha)
    protected = {**source.identity['protected_original_sha256'],str(engine):engine_original_sha}
    assert len(protected) == 40
    watched.update({str(candidate_source):engine_candidate_sha,str(original_copy):engine_original_sha})
    report = dict(work_package='WP-1332',baseline=str(BASELINE),baseline_sha256=BASELINE_SHA,
        control=str(CONTROL),control_sha256=CONTROL_SHA,source_identity=str(source.path),
        source_identity_sha256=digest(source.path),engine_applied_copies=engine_applied,
        patch=str(PATCH),patch_sha256=digest(PATCH),expected_source_and_dependency_sha256=expected,
        protected_original_sha256=protected,units=units,archives=[],compiled_targets=[],reused_baseline_units=31,
        all_consumers_compiled=False,link_passed=False,inputs_unchanged=False,source_restored=False,
        engine_source_overlays_applied=True,hardware_package_promoted=False)
    scratch = []
    try:
        with source:
            try:
                shutil.copyfile(candidate_source,engine)
                obj = output/'engine.cpp.obj'
                command = isolated_compile(rule(ENGINE,u['target']),obj)
                probe_obj = output/'dependency-only.o'
                probe = isolated_compile(rule(ENGINE,u['target']),probe_obj)
                assert probe.count('-MD') == 1
                probe[probe.index('-MD')] = '-M'
                subprocess.run(probe,cwd=ENGINE,env=sdk_environment(probe),check=True)
                deps = compiled_dependencies(probe_obj)
                if deps != set(u['dependency_paths']): raise RuntimeError('Window consumer dependency closure changed')
                verify({p:expected[p] for p in deps})
                print('WP1332_NATIVE_COMPILE_BEGIN engine=1 retained=31',flush=True)
                subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
                assert compiled_dependencies(obj) == deps
                verify({p:expected[p] for p in deps})
                units.append(dict(build=u['build'],target=u['target'],archive=u['archive'],
                    original_object=u['original_object'],original_sha256=u['original_sha256'],
                    candidate_object=str(obj),candidate_sha256=digest(obj),compile_command=command,
                    dependency_paths=sorted(deps),generated_dependencies_sha256=digest(Path(str(obj)+'.d'))))
                watched.update({str(obj):digest(obj),str(obj)+'.d':digest(Path(str(obj)+'.d'))})
                report['compiled_targets'] = [u['target']]
                report['all_consumers_compiled'] = True
            finally:
                shutil.copyfile(original_copy,engine)
                verify({str(engine):engine_original_sha})
        verify(protected)
        command = list(baseline['link_command'])
        for old in baseline['archives']:
            original = Path(old['original'])
            replacements = [v for v in units if v['archive'] == str(original)]
            members = archive_members(original)
            changed = {Path(v['candidate_object']).name:v for v in replacements}
            assert len(changed) == len(replacements)
            for name,v in changed.items():
                assert [h for n,h in members if n == name] == [v['original_sha256']]
            archive = output/Path(old['path']).name
            shutil.copyfile(original,archive)
            scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar),'rD',str(archive)]+[v['candidate_object'] for v in replacements],check=True)
            assert archive_members(archive) == [(n,changed[n]['candidate_sha256'] if n in changed else h) for n,h in members]
            h = digest(archive)
            untouched = str(original) != u['archive']
            if untouched and h != old['sha256']: raise RuntimeError('Unchanged archive did not reproduce WP1331')
            watched[str(archive)] = h
            report['archives'].append(dict(original=str(original),path=str(archive),sha256=h,
                ordered_member_payloads_verified=True,replaced_members=sorted(changed),
                unchanged_archive_reproduced_exactly=untouched))
            replace_link_input(command,Path(old['path']),archive)
        raw = output/'openmw-wp1332-v1-raw.elf'
        assert command.count('-o') == 1
        command[command.index('-o')+1] = str(raw)
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        print('WP1332_NATIVE_LINK_BEGIN rebuilt=1 retained=31',flush=True)
        subprocess.run(command,cwd=ENGINE,env=environment,check=True)
        report.update(raw_sha256=digest(raw),raw_bytes=raw.stat().st_size,link_passed=True)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent/name,output/name)
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p,h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['source_restored'] = source.restored and all(digest(Path(p)) == h for p,h in protected.items())
        (output/'candidate-identity.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    assert report['source_restored'] and report['inputs_unchanged'] and len(units) == 32
    for archive in scratch:
        assert archive.parent == output
        archive.unlink()
    print('WP1332_NATIVE_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__ == '__main__':
    main()
