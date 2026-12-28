#!/usr/bin/env python3
"""Rebuild all six UI-capacity consumers with exact controls and scoped restoration."""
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
from prepare_ui_capacity_wp1359 import HEADERS, transform
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1357-ui-observation-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '9fcc4f549d97b7f20f1cdfbef1f9f8b58652c51a610257d84ebac8831f944b4d'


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
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    parent = read(baseline['baseline'], baseline['baseline_sha256'])
    source = read(parent['source_identity'], parent['source_identity_sha256'])
    manifest = read(args.source_manifest)
    assert manifest['work_package'] == 'WP-1359' and set(manifest['files']) == set(HEADERS)
    candidates = {}
    for name, row in manifest['files'].items():
        original = watch(ROOT / name, row['original_sha256'])
        candidate = watch(args.source_manifest.resolve().parent / 'candidate' / name, row['candidate_sha256'])
        assert transform(name, original.read_text()) == candidate.read_text()
        candidates[str(original)] = candidate
    host = read(args.host_result)
    assert host['work_package'] == 'WP-1359' and host['actual_bridge_compiled']
    assert host['control_churn_reproduced'] and host['warm_535_array_uploads'] == 0 and host['warm_535_array_hits'] == 535
    assert host['deferred_handles_retained'] and host['modified_array_still_updates'] and host['all_resources_released']
    for p, h in host['checked_files_sha256'].items(): watch(p, h)
    for name in ('tools/build_ui_capacity_wp1359.py', 'tools/prepare_ui_capacity_wp1359.py'): watch(ROOT / name)
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if set(candidates).intersection(u['dependency_paths'])]
    names = {'GameShellBootstrap.cpp.obj', 'OsgMyGuiBridge.cpp.obj', 'myguirendermanager.cpp.obj',
        'LegacyGlRsxCommandSink.cpp.obj', 'RsxNativeWorldBackend.cpp.obj', 'RsxRenderDevice.cpp.obj'}
    assert len(units) == 34 and len(selected) == 6 and {Path(u['target']).name for u in selected} == names
    old_units = {u['target']: copy.deepcopy(u) for u in units}
    output.mkdir(parents=True)
    report = dict(work_package='WP-1359', diagnostic_only=True, baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        source_identity=parent['source_identity'], source_identity_sha256=parent['source_identity_sha256'],
        engine_applied_copies=copy.deepcopy(baseline['engine_applied_copies']),
        protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']),
        units=units, objects={}, archives=[], rebuilt_game_objects=6, retained_game_objects=28,
        original_consumers_reproduced=False, source_restored=False, link_passed=False,
        inputs_unchanged=False, production_baseline_promoted=False, hardware_package_promoted=False,
        menu_performance_fixed=False, map_rendering_accepted=False)
    saved_headers = {p: Path(p).read_bytes() for p in candidates}
    scratch = []
    try:
        with EngineSourceTransaction(parent['source_identity']) as transaction:
            applied = baseline['engine_applied_copies']
            saved_engine = {p: Path(p).read_bytes() for p in applied}
            try:
                for p, row in applied.items(): shutil.copyfile(watch(row['path'], row['sha256']), p)
                for variant in ('control', 'candidate'):
                    if variant == 'candidate':
                        for p, candidate in candidates.items(): shutil.copyfile(candidate, p)
                    for unit in selected:
                        target = unit['target']; old = old_units[target]
                        obj = output / variant / Path(target).name
                        obj.parent.mkdir(exist_ok=True)
                        command = isolated_compile(old['compile_command'], obj)
                        print('WP1359_COMPILE_BEGIN variant=%s unit=%s' % (variant, obj.name), flush=True)
                        subprocess.run(command, cwd=unit['build'], env=sdk_environment(command), check=True)
                        deps = compiled_dependencies(obj)
                        assert deps == set(old['dependency_paths']), target
                        hashes = {p: digest(Path(p)) for p in deps}
                        if variant == 'control':
                            assert digest(obj) == old['candidate_sha256'], 'Control did not reproduce: ' + target
                        else:
                            before = report['objects'][target]['control']['dependency_sha256']
                            for p, h in hashes.items():
                                assert h == (digest(candidates[p]) if p in candidates else before[p]), p
                        row = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                            dependency_sha256=hashes, dependency_file_sha256=digest(Path(str(obj) + '.d')))
                        report['objects'].setdefault(target, {})[variant] = row
                        if variant == 'candidate':
                            unit.update(candidate_object=str(obj), candidate_sha256=row['sha256'],
                                compile_command=command, generated_dependencies_sha256=row['dependency_file_sha256'])
                    if variant == 'control':
                        report['original_consumers_reproduced'] = True
                        print('WP1359_CONTROLS_PASS count=6', flush=True)
            finally:
                for p, data in saved_headers.items(): Path(p).write_bytes(data)
                for p, data in saved_engine.items(): Path(p).write_bytes(data)
        assert transaction.restored
        report['source_restored'] = True
        verify(watched)
        command = list(baseline['link_command'])
        for unit in selected:
            if unit['archive'] is None:
                replace_link_input(command, Path(old_units[unit['target']]['candidate_object']), Path(unit['candidate_object']))
        changed_archives = {u['archive'] for u in selected if u['archive'] is not None}
        for previous in baseline['archives']:
            origin = Path(previous['original'])
            replacements = {Path(u['candidate_object']).name: u for u in units if u['archive'] == str(origin)}
            members = archive_members(origin)
            for name, unit in replacements.items():
                assert [h for n, h in members if n == name] == [unit['original_sha256']]
                watch(unit['candidate_object'], unit['candidate_sha256'])
            archive = output / Path(previous['path']).name
            shutil.copyfile(origin, archive); scratch.append(archive)
            ar = Path(next(iter(replacements.values()))['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements.values()], check=True)
            assert archive_members(archive) == [(n, replacements[n]['candidate_sha256'] if n in replacements else h) for n,h in members]
            unchanged = str(origin) not in changed_archives
            if unchanged: assert digest(archive) == previous['sha256']
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                ordered_members_verified=True, baseline_reproduced_exactly=unchanged))
            replace_link_input(command, Path(previous['path']), archive)
        raw = output / 'openmw-wp1359-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        print('WP1359_NATIVE_LINK_BEGIN rebuilt=6 retained=28', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    finally:
        for p, data in saved_headers.items():
            if Path(p).read_bytes() != data: Path(p).write_bytes(data)
        report['changed_inputs'] = [p for p,h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = watched
        (output / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['inputs_unchanged'] and report['source_restored']
    for p in scratch:
        assert p.parent == output
        p.unlink()
    print('WP1359_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
