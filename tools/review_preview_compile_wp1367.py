#!/usr/bin/env python3
"""Independently review WP1367's single restored/applied-header accounting mismatch."""
import argparse
import copy
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_preview_native_wp1367 import ROOT, ENGINE, BASE, BASE_SHA
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = digest(path)
        assert expected is None or actual == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == actual, str(path)
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(check(path, expected).read_bytes())

    original = read(args.compiler_result)
    base = read(BASE, BASE_SHA)
    assert original['baseline_sha256'] == BASE_SHA and original['work_package'] == 'WP-1367'
    assert all(original[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled', 'source_restored'))
    assert not original['inputs_unchanged'] and not original['link_passed']
    catalog = str(ROOT/'platform/ps3/shader_pack/ShaderPermutationCatalog.hpp')
    assert original['changed_inputs'] == [catalog]
    retained = original['retained_root_controls'][catalog]
    assert original['watched_input_sha256'][catalog] == retained['sha256']
    check(retained['path'], retained['sha256'])
    host = read(original['host_result'], original['host_result_sha256'])
    restored = host['checked_files_sha256'][catalog]
    assert restored != retained['sha256']
    check(catalog, restored)
    for p, h in original['watched_input_sha256'].items():
        if p != catalog: check(p, h)
    for p, h in original['protected_original_sha256'].items(): check(p, h)

    source = read(original['source_identity'], original['source_identity_sha256'])
    control = {str(Path(source['source_root'])/p): row['production'] for p, row in source['files'].items()}
    control.update({p: row['path'] for p, row in base['engine_applied_copies'].items()})
    control.update({p: row['path'] for p, row in original['retained_root_controls'].items()})
    manifest = read(original['source_manifest'], original['source_manifest_sha256'])
    candidate = dict(control)
    for row in manifest['files']:
        rel = Path(row['relative'])
        check(row['control'], row['control_sha256'])
        candidate[str((ENGINE if rel.parts[0] == 'apps' else ROOT)/rel)] = str(check(row['candidate'], row['candidate_sha256']))
    old = {u['target']: u for u in base['units']}
    current = {u['target']: u for u in original['units']}
    assert len(original['objects']) == 16 and len(current) == 39
    for target, pair in original['objects'].items():
        assert set(pair) == {'control', 'candidate'}
        for variant, row in pair.items():
            obj = check(row['object'], row['sha256'])
            check(str(obj)+'.d', row['dependency_file_sha256'])
            assert compiled_dependencies(obj) == set(row['dependency_sha256'])
            mapping = control if variant == 'control' else candidate
            for p, h in row['dependency_sha256'].items(): check(mapping.get(p, p), h)
        expected = old[target]['candidate_sha256'] if target in old else current[target]['original_sha256']
        assert pair['control']['sha256'] == expected
        assert pair['candidate']['sha256'] == current[target]['candidate_sha256']
    check(__file__)
    reviewed = copy.deepcopy(original)
    reviewed.update(inputs_unchanged=True, changed_inputs=[], watched_input_sha256=checked,
        input_accounting_review=dict(original_report=str(args.compiler_result.resolve()),
            original_report_sha256=digest(args.compiler_result), prior_error=reviewed.pop('error'),
            path=catalog, temporary_applied_sha256=retained['sha256'], restored_original_sha256=restored,
            control_and_candidate_dependencies_rechecked=True, binaries_recompiled=False))
    assert reviewed['objects'] == original['objects'] and reviewed['units'] == original['units']
    args.output.write_text(json.dumps(reviewed, indent=2)+'\n')
    print('WP1367_PREVIEW_COMPILE_REVIEW_PASS controls=16 candidates=16 inputs='+str(len(checked))+' binaries_changed=0')


if __name__ == '__main__': main()
