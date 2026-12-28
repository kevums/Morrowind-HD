#!/usr/bin/env python3
"""Compile conservative UI clipping over the retained-capacity/global-map candidate."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from prepare_ui_clip_wp1361 import transform
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1360-global-map-publication-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '3174dcbb1bfdddd22d5f1eb9267db3d34016cb1a3512aa9c4aa120c068ada789'
HEADER = ROOT / 'platform/ps3/osg/OsgMyGuiBridge.hpp'


def candidate_command(old, obj, candidate):
    command = isolated_compile(old['compile_command'], obj)
    command[command.index('-c') + 1] = str(candidate)
    return command


def dependency_mapping(original, candidate):
    return {str(original): str(candidate), str(HEADER): str(candidate.with_suffix('.hpp')),
        str(original.with_name('OsgUiObservation.hpp')): str(candidate.with_name('OsgUiObservation.hpp'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    assert not output.exists()
    watched = {}
    def watch(path, expected=None):
        p = Path(path).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        watched[str(p)] = h
        return p
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    baseline = read(BASELINE, BASELINE_SHA)
    audit = read(args.baseline_audit)
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASELINE_SHA
    for p,h in audit['checked_files_sha256'].items(): watch(p,h)
    manifest = read(args.source_manifest)
    assert manifest['work_package'] == 'WP-1361'
    original = watch(manifest['original_source'], manifest['original_sha256'])
    candidate = watch(manifest['candidate_source'], manifest['candidate_sha256'])
    capacity = watch(manifest['capacity_header'], manifest['capacity_header_sha256'])
    clip = watch(manifest['clip_header'], manifest['clip_header_sha256'])
    assert transform(original.read_text()) == candidate.read_text()
    watch(candidate.with_suffix('.hpp'), digest(capacity))
    watch(candidate.with_name('OsgUiClip.hpp'), digest(clip))
    watch(candidate.with_name('OsgUiObservation.hpp'), digest(original.with_name('OsgUiObservation.hpp')))
    host = read(args.host_result)
    assert host['work_package'] == 'WP-1361' and all(host[k] for k in ('actual_bridge_compiled',
        'offscreen_upload_and_draw_avoided', 'reentry_uses_current_vertices',
        'partial_and_clip_edge_draws_preserved', 'input_bounds_checked', 'all_resources_released'))
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    watch(__file__); watch(ROOT / 'tools/prepare_ui_clip_wp1361.py'); watch(HEADER)
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if Path(u['target']).name == 'OsgMyGuiBridge.cpp.obj']
    assert len(selected) == 1 and len(units) == 34
    unit = selected[0]; old = copy.deepcopy(unit)
    assert Path(old['compile_command'][old['compile_command'].index('-c') + 1]) == original
    assert str(HEADER) in old['dependency_paths']
    assert not any(p.endswith('RsxNativeWorldBackend.hpp') for p in old['dependency_paths'])
    mapping = dependency_mapping(original, candidate)
    assert set(mapping) <= set(old['dependency_paths'])
    output.mkdir(parents=True)
    report = dict(work_package='WP-1361', diagnostic_only=True, baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        source_identity=baseline['source_identity'], source_identity_sha256=baseline['source_identity_sha256'],
        engine_applied_copies=copy.deepcopy(baseline['engine_applied_copies']),
        protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']),
        retained_ui_header_manifest=baseline['retained_ui_header_manifest'],
        retained_ui_header_manifest_sha256=baseline['retained_ui_header_manifest_sha256'],
        objects={}, units=units, archives=[], rebuilt_game_objects=1, retained_game_objects=33,
        original_consumer_reproduced=False, link_passed=False, inputs_unchanged=False, source_restored=False,
        production_baseline_promoted=False, hardware_package_promoted=False, menu_performance_fixed=False)
    scratch = []
    saved_header = HEADER.read_bytes()
    try:
        with EngineSourceTransaction(baseline['source_identity']) as transaction:
            applied = baseline['engine_applied_copies']
            saved = {p:Path(p).read_bytes() for p in applied}
            try:
                for p,row in applied.items(): shutil.copyfile(watch(row['path'], row['sha256']),p)
                shutil.copyfile(capacity, HEADER)
                for variant in ('control','candidate'):
                    obj = output / variant / 'OsgMyGuiBridge.cpp.obj'
                    obj.parent.mkdir()
                    command = isolated_compile(old['compile_command'], obj) if variant == 'control' else candidate_command(old,obj,candidate)
                    print('WP1361_COMPILE_BEGIN variant=' + variant, flush=True)
                    subprocess.run(command, cwd=unit['build'], env=sdk_environment(command), check=True)
                    deps = compiled_dependencies(obj)
                    expected = set(old['dependency_paths']) if variant == 'control' else {
                        mapping.get(p,p) for p in old['dependency_paths']} | {str(candidate.with_name('OsgUiClip.hpp'))}
                    assert deps == expected, (deps - expected, expected - deps)
                    hashes = {p:digest(Path(p)) for p in deps}
                    if variant == 'control':
                        assert digest(obj) == old['candidate_sha256'], 'UI-capacity control did not reproduce'
                        report['original_consumer_reproduced'] = True
                    else:
                        for p,h in report['objects']['control']['dependency_sha256'].items():
                            assert hashes[mapping.get(p,p)] == (digest(candidate) if p == str(original) else h), p
                    report['objects'][variant] = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                        dependency_sha256=hashes, dependency_file_sha256=digest(Path(str(obj)+'.d')))
                    if variant == 'candidate':
                        unit.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                            dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj)+'.d')))
            finally:
                HEADER.write_bytes(saved_header)
                for p,data in saved.items(): Path(p).write_bytes(data)
        assert transaction.restored
        report['source_restored'] = True
        verify(watched)
        command = list(baseline['link_command'])
        for previous in baseline['archives']:
            origin = Path(previous['original'])
            replacements = {Path(u['candidate_object']).name:u for u in units if u['archive'] == str(origin)}
            members = archive_members(origin)
            for name,u in replacements.items():
                assert [h for n,h in members if n == name] == [u['original_sha256']]
                watch(u['candidate_object'],u['candidate_sha256'])
            archive = output / Path(previous['path']).name
            shutil.copyfile(origin,archive); scratch.append(archive)
            ar = Path(next(iter(replacements.values()))['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar),'rD',str(archive)]+[u['candidate_object'] for u in replacements.values()],check=True)
            assert archive_members(archive) == [(n,replacements[n]['candidate_sha256'] if n in replacements else h) for n,h in members]
            unchanged = str(origin) != old['archive']
            if unchanged: assert digest(archive) == previous['sha256']
            report['archives'].append(dict(original=str(origin),path=str(archive),sha256=digest(archive),
                ordered_members_verified=True,baseline_reproduced_exactly=unchanged))
            replace_link_input(command,Path(previous['path']),archive)
        raw = output / 'openmw-wp1361-v1-raw.elf'
        command[command.index('-o')+1] = str(raw)
        report['link_command'] = command
        print('WP1361_NATIVE_LINK_BEGIN rebuilt=1 retained=33',flush=True)
        subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
        report.update(link_passed=True,raw_sha256=digest(raw),raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS','TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent/name,output/name)
    finally:
        if HEADER.read_bytes() != saved_header: HEADER.write_bytes(saved_header)
        report['changed_inputs'] = [p for p,h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = watched
        (output/'candidate-identity.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['inputs_unchanged'] and report['source_restored']
    for p in scratch:
        assert p.parent == output
        p.unlink()
    print('WP1361_NATIVE_LINK_PASS sha256='+report['raw_sha256'],flush=True)


if __name__ == '__main__':
    main()
