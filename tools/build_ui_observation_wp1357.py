#!/usr/bin/env python3
"""Compile one observed UI consumer atop WP1355, preserving the production tree."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from prepare_ui_observation_wp1357 import NAME, SOURCE_SHA, transform
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1355-global-map-image-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '5bc5d9fd2f4e04d1389a2b58e67f044524a6ad1b2e23819dc2ddd6f56975882b'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    watched = {}
    def watch(path, expected=None):
        p = Path(path).resolve(strict=True); h = digest(p)
        assert expected is None or h == expected, str(p)
        watched[str(p)] = h
        return p
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    baseline = read(BASELINE, BASELINE_SHA)
    assert baseline['work_package'] == 'WP-1355' and baseline['link_passed']
    audit = read(args.baseline_audit)
    assert audit['verification_passed'] and audit['work_package'] == 'WP-1355'
    assert audit['native_evidence'] == str(BASELINE)
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    manifest = read(args.source_manifest)
    assert manifest['diagnostic_only'] and manifest['original_sha256'] == SOURCE_SHA
    original = watch(ROOT / NAME, SOURCE_SHA)
    candidate = watch(manifest['candidate_source'], manifest['candidate_sha256'])
    observer = watch(manifest['observer_header'], manifest['observer_sha256'])
    assert transform(original.read_text()) == candidate.read_text()
    watch(ROOT / 'platform/ps3/osg/OsgUiObservation.hpp', manifest['observer_sha256'])
    host = read(args.host_result)
    assert all(host[k] for k in ('actual_bridge_compiled', 'observer_does_not_change_draws',
        'warm_89_array_traversal_hits', 'warm_535_distinct_array_traversal_churn_reproduced',
        'capacity_evictions_distinguished_from_modified_arrays'))
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    for name in ('tools/build_ui_observation_wp1357.py', 'tools/prepare_ui_observation_wp1357.py'):
        watch(ROOT / name)
    units = copy.deepcopy(baseline['units'])
    matches = [u for u in units if Path(u['candidate_object']).name == 'OsgMyGuiBridge.cpp.obj']
    assert len(matches) == 1 and len(units) == 34
    old = matches[0]
    output.mkdir(parents=True)
    objects = {}
    for variant, source in [('control', original), ('candidate', candidate)]:
        obj = output / variant / 'OsgMyGuiBridge.cpp.obj'
        obj.parent.mkdir()
        command = isolated_compile(rule(ENGINE, old['target']), obj)
        if variant == 'candidate':
            matches = [i for i, token in enumerate(command) if not token.startswith('-')
                and Path(token).name == 'OsgMyGuiBridge.cpp']
            assert len(matches) == 1 and Path(command[matches[0]]).resolve() == original
            command[matches[0]] = str(source)
            command.append('-I' + str(original.parent))
        print('WP1357_COMPILE_BEGIN variant=' + variant, flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        deps = compiled_dependencies(obj)
        hashes = {p: digest(watch(p)) for p in deps}
        if variant == 'control':
            assert digest(obj) == old['candidate_sha256'], 'WP1355 UI consumer did not reproduce'
            assert deps == set(old['dependency_paths'])
        else:
            before = set(objects['control']['dependency_sha256'])
            assert before - {str(original)} <= deps
            assert str(original) not in deps and str(candidate) in deps and str(observer) in deps
            for p in before & deps:
                assert hashes[p] == objects['control']['dependency_sha256'][p]
        objects[variant] = dict(object=str(obj), sha256=digest(obj), compile_command=command,
            dependency_sha256=hashes, dependency_file_sha256=digest(Path(str(obj) + '.d')))
    replacement = copy.deepcopy(old)
    replacement.update(candidate_object=objects['candidate']['object'], candidate_sha256=objects['candidate']['sha256'],
        compile_command=objects['candidate']['compile_command'], dependency_paths=sorted(objects['candidate']['dependency_sha256']),
        generated_dependencies_sha256=objects['candidate']['dependency_file_sha256'])
    units[units.index(old)] = replacement
    report = dict(work_package='WP-1357', diagnostic_only=True, baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result), objects=objects,
        units=units, engine_applied_copies=copy.deepcopy(baseline['engine_applied_copies']),
        protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']), archives=[],
        rebuilt_game_objects=1, retained_game_objects=33, link_passed=False, inputs_unchanged=False,
        production_baseline_promoted=False, hardware_package_promoted=False, menu_performance_fixed=False,
        actual_menu_cache_churn_observed=False, map_rendering_accepted=False)
    scratch = []
    command = list(baseline['link_command'])
    ar = Path(command[0]).with_name('ppu-ar')
    try:
        for previous in baseline['archives']:
            origin = Path(previous['original'])
            changed = {Path(u['candidate_object']).name: u for u in units if u['archive'] == str(origin)}
            members = archive_members(origin)
            for name, unit in changed.items():
                assert [h for n, h in members if n == name] == [unit['original_sha256']]
                watch(unit['candidate_object'], unit['candidate_sha256'])
            archive = output / Path(previous['path']).name
            shutil.copyfile(origin, archive); scratch.append(archive)
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in changed.values()], check=True)
            assert archive_members(archive) == [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]
            unchanged = str(origin) != old['archive']
            if unchanged: assert digest(archive) == previous['sha256']
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                ordered_members_verified=True, baseline_reproduced_exactly=unchanged))
            replace_link_input(command, Path(previous['path']), archive)
        raw = output / 'openmw-wp1357-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        verify(watched)
        print('WP1357_NATIVE_LINK_BEGIN rebuilt=1 retained=33 diagnostic_only=1', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = watched
        (output / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['inputs_unchanged']
    for p in scratch:
        assert p.parent == output
        p.unlink()
    print('WP1357_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__': main()
