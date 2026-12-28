#!/usr/bin/env python3
"""Reproduce the four shipped New Game units before placing diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1374-first-frame-nativepack-v1/candidate-identity.json'
BASE_SHA = '6b351d0394193b7a670bef939a2368fe70789a21b67f77eb40f138ecae61b37d'
STEMS = ('mwgui/mainmenu', 'mwstate/statemanagerimp', 'mwgui/windowmanagerimp', 'mwworld/worldimp')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = digest(path)
        assert expected is None or actual == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == actual
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    audit = read(ROOT/'reports/renderer/wp1374-first-frame-native-audit-v1.json')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    archive = ENGINE/'apps/openmw/libopenmw-lib.a'
    watch(archive, audit['checked_files_sha256'][str(archive)])
    members = archive_members(archive)
    previous = {u['target']: u for u in baseline['units']}
    old_engine = read(ROOT/'artifacts/diagnostics/wp1330-first-person-nativepack-v1/candidate-identity.json')
    controls = {p: watch(r['path'], r['sha256']) for p, r in baseline['retained_root_controls'].items()}
    engine_sources = read(baseline['source_identity'], baseline['source_identity_sha256'])
    controls.update({str(SOURCE/p): watch(r['production'], r['production_sha256'])
        for p, r in engine_sources['files'].items()})
    controls.update({p: watch(r['path'], r['sha256']) for p, r in baseline['engine_applied_copies'].items()})
    recent = read(baseline['source_manifest'], baseline['source_manifest_sha256'])
    for row in recent['files']:
        controls[str((ROOT/row['relative']).resolve())] = watch(row['candidate'], row['candidate_sha256'])
    units = []
    for stem in STEMS:
        target = 'apps/openmw/CMakeFiles/openmw-lib.dir/' + stem + '.cpp.obj'
        source = SOURCE/'apps/openmw'/ (stem + '.cpp')
        original = ENGINE/target
        assert [h for n, h in members if n == original.name] == [digest(original)]
        watch(original)
        retained = previous.get(target)
        if retained:
            obj = watch(retained['candidate_object'], retained['candidate_sha256'])
            deps = compiled_dependencies(obj)
            assert deps == set(retained['dependency_paths'])
            command = retained['compile_command']
            expected_object = retained['candidate_sha256']
        else:
            lines = subprocess.check_output(['ninja', '-C', str(ENGINE), '-t', 'deps', target], text=True).splitlines()
            assert lines[0].startswith(target + ': #deps ') and '(VALID)' in lines[0]
            deps = {str(Path(line.strip()).resolve()) for line in lines[1:] if line.startswith('    ')}
            command = rule(ENGINE, target)
            expected_object = digest(original)
        inputs = {p: digest(watch(controls.get(p, p))) for p in sorted(deps)}
        if retained:
            for p in deps:
                assert inputs[p] == old_engine['expected_source_and_dependency_sha256'][p], p
        units.append(dict(target=target, source=str(source), build=str(ENGINE), archive=str(archive),
            original_object=str(original), original_sha256=digest(original), expected_object_sha256=expected_object,
            inherited_candidate=bool(retained), compile_command=command, dependency_sha256=inputs,
            dependency_paths=sorted(deps), reproduced_exactly=False))
    needed = {p for u in units for p in u['dependency_paths']}
    selected = {p: v for p, v in controls.items() if p in needed}
    originals = {p: Path(p).read_bytes() for p in selected}
    original_hashes = {p: digest(watch(p)) for p in originals}
    for name in ('build.ninja', '.ninja_deps', '.ninja_log'):
        watch(ENGINE/name)
    watch(__file__)
    out.mkdir(parents=True)
    report = dict(work_package='WP-1375', baseline=str(BASE), baseline_sha256=BASE_SHA,
        units=units, protected_original_sha256=original_hashes,
        all_controls_reproduced_exactly=False, source_restored=False, inputs_unchanged=False,
        control_sources={}, changed_inputs=[], package_changed=False, runtime_tested=False)

    def save():
        (out/'control-result.json').write_text(json.dumps(report, indent=2)+'\n')

    try:
        for target, source in selected.items():
            shutil.copyfile(source, target)
        for unit in units:
            source = Path(unit['source'])
            saved = out/'source'/source.relative_to(SOURCE)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, saved)
            report['control_sources'][str(source)] = dict(path=str(saved), sha256=digest(saved))
            obj = out/'objects'/Path(unit['target']).name
            obj.parent.mkdir(exist_ok=True)
            command = isolated_compile(unit['compile_command'], obj)
            for p, h in unit['dependency_sha256'].items():
                assert digest(p) == h, p
            print('WP1375_CONTROL_BEGIN target='+unit['target'], flush=True)
            subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
            assert compiled_dependencies(obj) == set(unit['dependency_paths'])
            unit.update(control_object=str(obj), control_object_sha256=digest(obj),
                control_compile_command=command, generated_dependencies_sha256=digest(str(obj)+'.d'))
            unit['reproduced_exactly'] = digest(obj) == unit['expected_object_sha256']
            save()
            assert unit['reproduced_exactly'], unit['target']
            print('WP1375_CONTROL_PASS target='+unit['target'], flush=True)
        report['all_controls_reproduced_exactly'] = True
    except BaseException as error:
        report['error'] = repr(error)
        raise
    finally:
        for p, data in originals.items():
            Path(p).write_bytes(data)
        report['source_restored'] = all(digest(p) == h for p, h in original_hashes.items())
        report['changed_inputs'] = [p for p, h in checked.items() if digest(p) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['checked_files_sha256'] = checked
        save()
    assert report['source_restored'] and report['inputs_unchanged']
    print('WP1375_ALL_CONTROLS_PASS count=4 originals_restored=1', flush=True)


if __name__ == '__main__':
    main()
