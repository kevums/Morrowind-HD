#!/usr/bin/env python3
"""Build one CPU global-map publication consumer atop the UI-capacity candidate."""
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
from prepare_global_map_publication_wp1360 import transform
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1359-ui-capacity-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '4bb1f27b57691c65894dc990922762becc01d99892529af0a0012370b0a5d626'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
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
    assert manifest['work_package'] == 'WP-1360'
    original = watch(manifest['original_source'], manifest['original_sha256'])
    candidate = watch(manifest['candidate_source'], manifest['candidate_sha256'])
    header = watch(manifest['publication_header'], manifest['publication_header_sha256'])
    assert transform(original.read_text()) == candidate.read_text()
    host = read(manifest['host_result'], manifest['host_result_sha256'])
    assert host['host_tests_passed'] and host['actual_ui_bridge_compiled']
    for p,h in host['checked_files_sha256'].items(): watch(p,h)
    for name in ('tools/build_global_map_publication_wp1360.py', 'tools/prepare_global_map_publication_wp1360.py'): watch(ROOT / name)
    source = read(baseline['source_identity'], baseline['source_identity_sha256'])
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if Path(u['target']).name == 'globalmap.cpp.obj']
    assert len(selected) == 1 and len(units) == 34
    unit = selected[0]; old = copy.deepcopy(unit)
    command_source = Path(old['compile_command'][old['compile_command'].index('-c') + 1]).resolve()
    applied = copy.deepcopy(baseline['engine_applied_copies'])
    assert applied[str(command_source)]['sha256'] == manifest['original_sha256']
    applied[str(command_source)] = dict(path=str(candidate), sha256=digest(candidate))
    assert not any(p.endswith(('OsgMyGuiBridge.hpp', 'RsxNativeWorldBackend.hpp')) for p in old['dependency_paths'])
    output.mkdir(parents=True)
    report = dict(work_package='WP-1360', diagnostic_only=True, baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
        source_identity=baseline['source_identity'], source_identity_sha256=baseline['source_identity_sha256'],
        engine_applied_copies=applied, protected_original_sha256=copy.deepcopy(baseline['protected_original_sha256']),
        retained_ui_header_manifest=baseline['source_manifest'], retained_ui_header_manifest_sha256=baseline['source_manifest_sha256'],
        objects={}, units=units, archives=[], rebuilt_game_objects=1, retained_game_objects=33,
        original_consumer_reproduced=False, link_passed=False, inputs_unchanged=False, source_restored=False,
        local_map_pixels_produced=False, runtime_map_visibility_accepted=False,
        production_baseline_promoted=False, hardware_package_promoted=False)
    scratch = []
    try:
        with EngineSourceTransaction(baseline['source_identity']) as transaction:
            saved = {p:Path(p).read_bytes() for p in applied}
            try:
                for p,row in baseline['engine_applied_copies'].items():
                    shutil.copyfile(watch(row['path'], row['sha256']), p)
                for variant in ('control', 'candidate'):
                    if variant == 'candidate': shutil.copyfile(candidate, command_source)
                    obj = output / variant / 'globalmap.cpp.obj'
                    obj.parent.mkdir()
                    command = isolated_compile(old['compile_command'], obj)
                    print('WP1360_COMPILE_BEGIN variant=' + variant, flush=True)
                    subprocess.run(command, cwd=unit['build'], env=sdk_environment(command), check=True)
                    deps = compiled_dependencies(obj)
                    expected = set(old['dependency_paths']) | ({str(header)} if variant == 'candidate' else set())
                    assert deps == expected
                    hashes = {p:digest(Path(p)) for p in deps}
                    if variant == 'control':
                        assert digest(obj) == old['candidate_sha256'], 'Global-map control did not reproduce'
                        report['original_consumer_reproduced'] = True
                    else:
                        before = report['objects']['control']['dependency_sha256']
                        for p,h in hashes.items():
                            expected_hash = digest(candidate) if p == str(command_source) else digest(header) if p == str(header) else before[p]
                            assert h == expected_hash, p
                    report['objects'][variant] = dict(object=str(obj), sha256=digest(obj), compile_command=command,
                        dependency_sha256=hashes, dependency_file_sha256=digest(Path(str(obj) + '.d')))
                    if variant == 'candidate':
                        unit.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                            dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
            finally:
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
                watch(u['candidate_object'], u['candidate_sha256'])
            archive = output / Path(previous['path']).name
            shutil.copyfile(origin, archive); scratch.append(archive)
            ar = Path(next(iter(replacements.values()))['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements.values()], check=True)
            assert archive_members(archive) == [(n,replacements[n]['candidate_sha256'] if n in replacements else h) for n,h in members]
            unchanged = str(origin) != old['archive']
            if unchanged: assert digest(archive) == previous['sha256']
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                ordered_members_verified=True, baseline_reproduced_exactly=unchanged))
            replace_link_input(command, Path(previous['path']), archive)
        raw = output / 'openmw-wp1360-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        print('WP1360_NATIVE_LINK_BEGIN rebuilt=1 retained=33', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    finally:
        report['changed_inputs'] = [p for p,h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = watched
        (output / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['inputs_unchanged'] and report['source_restored']
    for p in scratch:
        assert p.parent == output
        p.unlink()
    print('WP1360_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()
