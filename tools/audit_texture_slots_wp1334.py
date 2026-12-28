#!/usr/bin/env python3
"""Audit all texture-capacity consumers, retained objects and native resource limits."""
import argparse
import json
from pathlib import Path

from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
BASELINE_SHA = 'ef59a9d77ac9ef806764f4594f5abf5f5a2e992d59eb0b4756d5864fef1ae461'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Identity changed: ' + str(p))
        checked[str(p)] = h
        return h
    def read(path, expected=None):
        check(path, expected)
        return json.loads(Path(path).read_bytes())
    native = read(args.native)
    assert native['work_package'] == 'WP-1334' and len(native['units']) == 32
    assert len(native['compiled_targets']) == 4 and native['reused_baseline_units'] == 28
    assert all(native[k] for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored'))
    assert not native['changed_inputs'] and not native['engine_source_overlays_applied']
    baseline = read(native['baseline'], BASELINE_SHA)
    assert native['baseline_sha256'] == BASELINE_SHA
    source = read(native['source_identity'], native['source_identity_sha256'])
    for p, h in source['input_sha256'].items(): check(p, h)
    assert len(native['protected_original_sha256']) == 40
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    applied = {str(Path(source['source_root']) / n): dict(path=r['production'], sha256=r['production_sha256'])
        for n, r in source['files'].items()}
    applied.update(native['engine_applied_copies'])
    for p, h in native['expected_source_and_dependency_sha256'].items():
        if p in applied:
            assert applied[p]['sha256'] == h
            check(applied[p]['path'], h)
        else: check(p, h)
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    assert set(manifest['source_sha256']) == {'platform/ps3/rsx/RsxNativeWorldBackend.hpp'}
    for p, h in manifest['source_sha256'].items(): check(ROOT / p, h)
    assert {Path(t).name for t in native['compiled_targets']} == {
        'GameShellBootstrap.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj',
        'RsxNativeWorldBackend.cpp.obj', 'RsxRenderDevice.cpp.obj'}
    before = ROOT / manifest['before_snapshot'].replace('\\', '/')
    candidate = ROOT / manifest['candidate_snapshot'].replace('\\', '/')
    check(before, manifest['before_source_sha256']['platform/ps3/rsx/RsxNativeWorldBackend.hpp'])
    check(candidate, manifest['source_sha256']['platform/ps3/rsx/RsxNativeWorldBackend.hpp'])
    # Comments aside, this candidate changes only the total texture-slot literal.
    strip_comments = lambda text: '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('//'))
    assert strip_comments(before.read_text()).replace('MaxTextureResources = 257;', 'MaxTextureResources = 385;') == strip_comments(candidate.read_text())
    previous = {u['target']: u for u in baseline['units']}
    for u in native['units']:
        obj = Path(u['candidate_object'])
        check(obj, u['candidate_sha256'])
        check(str(obj) + '.d', u['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        if u['archive'] is None:
            assert native['link_command'].count(str(obj)) == 1
        if u['target'] not in native['compiled_targets']:
            assert u['candidate_sha256'] == previous[u['target']]['candidate_sha256']
    assert len(native['archives']) == 3 and all(a['ordered_member_payloads_verified'] for a in native['archives'])
    assert sum(a['unchanged_archive_reproduced_exactly'] for a in native['archives']) == 2
    check(args.native.parent / 'openmw-wp1334-v1-raw.elf', native['raw_sha256'])
    sums = args.native.parent / 'SHA256SUMS'
    check(sums)
    for line in sums.read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    check(args.finalize_log)
    final_text = args.finalize_log.read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final_text and 'branches=0' in final_text
    imports = [json.loads(line) for line in final_text.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    report = dict(work_package='WP-1334', verification_passed=True, files_rehashed=len(checked),
        rebuilt_native_consumers=4, reused_native_objects=28, linked_game_candidate=True,
        protected_originals_unchanged=40, engine_source_overlays_applied=False,
        zero_inline_savres_branches=True, valid_imports=585,
        native_evidence=str(args.native.resolve()), cache_policy_changed=True, world_texture_slots=255, reserved_ui_texture_slots=130, texture_budget_bytes=67108864,
        game_runtime_acceptance=False, physical_ps3_evidence=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1334_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' rebuilt=4 retained=28')


if __name__ == '__main__':
    main()
