#!/usr/bin/env python3
"""Verify the signed WP1366 update and retain the limits of its runtime evidence."""
import json
from pathlib import Path

from audit_hardware_package_wp1362 import sfo_strings
import prepare_movement_hardware_wp1366 as hardware
from stage_physical_video_handoff_wp939 import sha256_file


def main():
    root = hardware.ROOT
    label = 'wp1366-v2.41-maps-new-game'
    package = root / 'artifacts/updates' / label
    source = root / 'artifacts/diagnostics/wp1366-maps-movement-hardware'
    output = root / 'reports/input/wp1366-hardware-package.json'
    assert not output.exists()
    checked = {}

    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = sha256_file(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path):
        return json.loads(check(path).read_bytes())

    identity = read(source / 'result.json')
    native = read(root / 'reports/input/wp1366-native-audit-v1.json')
    isolation = read(root / 'reports/input/wp1366-isolation-recheck.json')
    correction = read(root / 'reports/input/wp1366-stage-metadata-correction-v1.json')
    assert identity['version'] == '02.41' and identity['production_baseline'] == 'WP-1350'
    assert identity['controlled_game_objects'] == native['rebuilt_game_objects'] + native['retained_game_objects'] == 38
    assert native['verification_passed'] and native['import_count'] == 585
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert identity['native_identity_sha256'] == native['native_identity_sha256'] == isolation['native_identity_sha256']
    check(hardware.NATIVE / 'candidate-identity.json', identity['native_identity_sha256'])
    assert identity['linked_sha256'] == isolation['isolated_sha256']
    check(source / 'result.json', correction['corrected_stage_identity_sha256'])
    assert correction['binary_unchanged'] and correction['payload_manifest_unchanged']
    run_checks = {}
    for kind in ('prompts', 'movement'):
        # The early movement probe preceded the scripted tutorial; retain its failure.
        version = 2 if kind == 'movement' else 1
        review_path = root / f'reports/input/wp1366-new-game-{kind}-review-v{version}.json'
        review = read(review_path)
        visual = read(root / f'reports/input/wp1366-new-game-{kind}-visual-v{version}.json')
        check(review_path, visual['runtime_review_sha256'])
        assert all(review[k] for k in ('closed_and_audited', 'ordinary_entry_checks_passed',
            'name_entry_verified', 'no_internal_chargen_automation', 'pixel_fnv_verified'))
        assert review['eboot_sha256'] == visual['eboot_sha256'] == identity['eboot_sha256']
        assert visual['framebuffer_inspected'] and visual['scene_visibility_accepted']
        for path, value in review['checked_files_sha256'].items():
            check(path, value)
        check(review['frame_path'], visual['native_frame_sha256'])
        check(Path(review['frame_path']).with_suffix('.png'), visual['png_sha256'])
        evidence = root / f'reports/runtime/wp1366-new-game-{kind}-rpcs3-{version:04d}'
        runtime = read(evidence / 'wp1366-new-game-visible-result.json')
        assert runtime['passed'] and all(runtime['checks'].values())
        assert runtime['eboot_sha256'] == identity['eboot_sha256']
        assert runtime['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
        payload = read(evidence / 'post-run-payload-audit.json')
        assert payload['passed'] and payload['selected_rpcs3_stopped']
        assert (payload['payload_count'], payload['owner_count']) == (398, 6)
        run_checks[kind] = len(runtime['checks'])
        if kind == 'prompts':
            assert visual['none_movement_labels_absent'] and len(visual['controller_direction_labels_visible']) == 4
            check(evidence / 'hardware-stage-identity.json', correction['previous_stage_identity_sha256'])
        else:
            assert review['movement_input_requested'] and visual['movement_visually_verified']
            check(evidence / 'hardware-stage-identity.json', correction['corrected_stage_identity_sha256'])

    earlier = read(root / 'reports/input/wp1366-new-game-movement-visual-v1.json')
    assert not earlier['movement_visually_verified'] and earlier['tutorial_still_visible']

    # These are inherited map checks. They do not certify this exact image's
    # full map behavior or turn prior unreadable diagnostic counters into passes.
    local = read(root / 'reports/renderer/wp1365-local-map-walk-visual-review-v1.json')
    global_map = read(root / 'reports/renderer/wp1365-global-map-visual-review-v1.json')
    assert local['closed_and_audited'] and local['short_right_strafe_map_update_accepted']
    assert global_map['closed_and_audited'] and global_map['initial_mono_deferred_publication_accepted']
    for prior in (local, global_map):
        for row in prior['pngs']:
            check(row['path'], row['sha256'])
        for path, value in prior['checked_files_sha256'].items():
            check(path, value)
    raw = read(package / 'PACKAGE-VERIFICATION.json')
    assert raw['verified'] and (raw['files'], raw['directories'], raw['items']) == (398, 63, 461)
    assert raw['content_id'] == 'UP0001-OMWP00010_00-0000000000000000'
    manifest = check(source / 'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    check(package / 'PAYLOAD-SHA256SUMS', identity['payload_manifest_sha256'])
    files = set()
    for line in manifest.read_text().splitlines():
        value, name = line.split('  ./', 1)
        rel = Path(name)
        assert not rel.is_absolute() and '..' not in rel.parts
        assert name not in files
        files.add(name)
        check(source / 'stage' / rel, value)
        check(package / 'stage' / rel, value)
    assert len(files) == 398
    for stage in (source / 'stage', package / 'stage'):
        assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} == files
        for path in stage.rglob('*'):
            assert not path.is_symlink() and not (hasattr(path, 'is_junction') and path.is_junction())
            assert path.suffix.lower() not in {'.esm', '.esp', '.bsa', '.ba2', '.omwaddon', '.omwgame', '.omwsave', '.w1366of'}
        for name in hardware.EXCLUDED:
            assert not (stage / 'USRDIR/openmw' / name).exists()
    strings = sfo_strings((package / 'stage/PARAM.SFO').read_bytes())
    assert strings['TITLE_ID'] == 'OMWP00010' and strings['APP_VER'] == strings['VERSION'] == '02.41'
    assert strings['CATEGORY'] == 'HG'
    raw_pkg = check(package / f'openmw-ps3-{label}-update.pkg', raw['raw_package_sha256'])
    final = check(package / f'openmw-ps3-{label}-update.gnpdrm.pkg')
    assert final.stat().st_size == raw_pkg.stat().st_size == raw['package_bytes']
    assert final.read_bytes()[:4] == b'\x7fPKG' and sha256_file(final) != sha256_file(raw_pkg)
    for name in ('PACKAGE-CONTENTS.txt', 'SHA256SUMS'):
        check(package / name)
    for name in ('tools/prepare_movement_hardware_wp1366.py', 'tools/package_maps_movement_hardware_wp1366.py',
            'tools/audit_hardware_package_wp1366.py', 'config/param-openmw-wp1366-maps-movement.xml',
            'reports/input/wp1366-hardware-stage-v1.log', 'reports/input/wp1366-hardware-package-v1.log'):
        check(root / name)
    result = dict(work_package='WP-1366', version='02.41', production_baseline='WP-1350',
        hardware_package_promoted=True, production_baseline_promoted=False,
        final_package=str(final), final_package_bytes=final.stat().st_size, final_package_sha256=sha256_file(final),
        title_id=strings['TITLE_ID'], fresh_profile=identity['fresh_profile'], raw_package_verified=True,
        payloads=398, directories=63, items=461, source_and_package_stage_unchanged=True,
        owner_content_included=False, save_fixture_included=False, controlled_game_objects=38,
        exact_image_new_game_checks=run_checks, ordinary_name_entry_verified=True,
        tutorial_dismissal_and_forward_movement_verified=True, inherited_initial_local_global_map_checks=True,
        full_map_behavior_accepted=False, full_chargen_accepted=False, actor_preview_fixed=False,
        remaining_mouse_look_wording=True, physical_ps3_evidence=False, hardware_fps_verified=False,
        eboot_sha256=identity['eboot_sha256'], payload_manifest_sha256=identity['payload_manifest_sha256'],
        checked_files_sha256=checked)
    hardware.write_json(output, result)
    print(json.dumps({k: v for k, v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
