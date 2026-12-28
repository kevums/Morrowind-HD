#!/usr/bin/env python3
"""Rehash the tested New Game image, evidence, and install-over diagnostic package."""
import json
from pathlib import Path

from audit_hardware_package_wp1362 import sfo_strings
from prepare_nearby_hardware_wp1353 import EXCLUDED
from control_new_game_units_wp1375 import ROOT, digest


def main():
    label = 'wp1381-v2.46-main-scene-clear'
    package = ROOT/'artifacts/updates'/label
    source = ROOT/'artifacts/diagnostics/wp1381-main-scene-hardware-v1'
    output = ROOT/'reports/input/wp1381-hardware-package.json'
    assert not output.exists()
    checked = {}

    def check(path, expected=None):
        path = str(path)
        if path.startswith('F:\\') and str(ROOT).startswith('/mnt/f/'):
            path = '/mnt/f/'+path[3:].replace('\\','/')
        path = Path(path).resolve(strict=True)
        value = digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path): return json.loads(check(path).read_bytes())

    identity = read(source/'result.json')
    native = read(ROOT/'reports/renderer/wp1379-main-scene-native-audit-v1.json')
    isolation = read(ROOT/'reports/input/wp1379-main-scene-isolation-recheck-v1.json')
    visual = read(ROOT/'reports/input/wp1381-new-game-visual-v1.json')
    # All display observations used this unchanged executable; fixtures differed.
    profile_reviews = (
        ('reports/input/wp1379-main-scene-frame-packed-review-v1.json', 2),
        ('reports/input/wp1379-main-scene-mono-review-v1.json', 0),
        ('reports/input/wp1380-sequential-review-v1.json', 3),
        ('reports/input/wp1380-sbs-review-v1.json', 4),
    )
    profile_seals = {'reports/input/wp1379-main-scene-frame-packed-review-v1.json': '40b38f05f94bb81330be9a852a329e2adecd6da4759d5855b00e0de873454978', 'reports/input/wp1379-main-scene-mono-review-v1.json': 'dfe8173b3d50f965ea82e4eee5ec207258382b8baf2821db8003e366165f25e6', 'reports/input/wp1380-sequential-review-v1.json': 'c1482a09603029fd9db47a24aa9a7896eb7d0fd0f97a05defad5a2ae1ac50353', 'reports/input/wp1380-sbs-review-v1.json': 'e06a96fe8ea4947b0ce1070edd0fdea3459fbf3105ae6420e53bd47b0fcd3737'}
    for relative, profile in profile_reviews:
        assert digest(ROOT/relative) == profile_seals[relative]
        evidence_review = json.loads((ROOT/relative).read_bytes())
        check(ROOT/relative, profile_seals[relative])
        for name, value in evidence_review['checked_files_sha256'].items():
            check(name, value)
        assert evidence_review['closed_and_audited'] and evidence_review['original_runner_passed']
        assert evidence_review['eboot_sha256'] == identity['eboot_sha256']
        assert evidence_review['display_profile'] == profile and evidence_review['scoped_checks'] == 40
        assert not evidence_review['original_failed_checks']
    assert identity['version'] == '02.46' and identity['diagnostic_only'] and not identity['hardware_freeze_resolved']
    assert native['verification_passed'] and native['import_count'] == 585
    assert native['rebuilt_game_objects'] == 3 and native['retained_game_objects'] == 39
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged'] == 5
    assert identity['native_identity_sha256'] == native['native_identity_sha256'] == isolation['native_identity_sha256']
    assert identity['linked_sha256'] == isolation['isolated_sha256']
    check(ROOT/'artifacts/diagnostics/wp1379-main-scene-nativepack-v1/candidate-identity.json',identity['native_identity_sha256'])
    assert visual['framebuffer_inspected'] and visual['starting_ship_visible']
    assert not visual['physical_ps3_evidence'] and not visual['hardware_freeze_resolved']
    review_path = ROOT/'reports/input/wp1381-new-game-review-v1.json'
    review = read(review_path)
    check(review_path,visual['review_sha256'])
    assert all(review[k] for k in ('closed_and_audited','scoped_runtime_checks_passed',
        'ordinary_new_game_dispatch_complete','name_entry_verified','pixel_fnv_verified',
        'lossless_conversion_verified','first_flip_completed','durable_and_stdout_progress_match'))
    assert review['eboot_sha256'] == identity['eboot_sha256']
    assert not review['physical_ps3_evidence'] and not review['hardware_freeze_resolved']
    for path,value in review['checked_files_sha256'].items(): check(path,value)
    evidence = ROOT/'reports/runtime/wp1381-new-game-rpcs3-0001'
    for name,source_name in (
        ('executed-runner.ps1','scripts/run-main-scene-new-game-rpcs3-wp1381.ps1'),
        ('executed-helper.py','scripts/wp1373-vgamepad-ui.py'),
        ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
        check(evidence/name,digest(check(ROOT/source_name)))
    check(evidence/'new-game-native.png',review['png_sha256'])
    assert review['png_sha256'] == visual['png_sha256']
    runtime = read(evidence/'wp1381-new-game-result.json')
    assert runtime['passed'] and all(runtime['checks'].values()) and len(runtime['checks']) == 50
    assert runtime['eboot_sha256'] == identity['eboot_sha256']
    assert runtime['hardware_payload_manifest_sha256'] == identity['payload_manifest_sha256']
    audit = read(evidence/'post-run-payload-audit.json')
    assert audit['passed'] and audit['selected_rpcs3_stopped']
    assert (audit['payload_count'],audit['owner_count']) == (398,6)
    check(evidence/'hardware-stage-identity.json',digest(source/'result.json'))
    raw = read(package/'PACKAGE-VERIFICATION.json')
    assert raw['verified'] and (raw['files'],raw['directories'],raw['items']) == (398,63,461)
    assert raw['content_id'] == 'UP0001-OMWP00010_00-0000000000000000'
    manifest = check(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    check(package/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    names = set()
    for line in manifest.read_text().splitlines():
        value,name = line.split('  ./',1)
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts and name not in names
        names.add(name)
        check(source/'stage'/relative,value)
        check(package/'stage'/relative,value)
    assert len(names) == 398
    for stage in (source/'stage',package/'stage'):
        assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()} == names
        for path in stage.rglob('*'):
            assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
            assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1379of'}
        for name in EXCLUDED: assert not (stage/'USRDIR/openmw'/name).exists()
    strings = sfo_strings((package/'stage/PARAM.SFO').read_bytes())
    assert strings['TITLE_ID'] == 'OMWP00010' and strings['APP_VER'] == strings['VERSION'] == '02.46'
    assert strings['CATEGORY'] == 'HG'
    raw_pkg = check(package/f'openmw-ps3-{label}-update.pkg',raw['raw_package_sha256'])
    final = check(package/f'openmw-ps3-{label}-update.gnpdrm.pkg')
    assert final.stat().st_size == raw_pkg.stat().st_size == raw['package_bytes']
    assert final.read_bytes()[:4] == b'\x7fPKG' and digest(final) != digest(raw_pkg)
    for name in ('PACKAGE-CONTENTS.txt','SHA256SUMS'): check(package/name)
    for name in ('tools/prepare_main_scene_hardware_wp1381.py','tools/package_main_scene_hardware_wp1381.py',
        'tools/audit_main_scene_hardware_wp1381.py','config/param-openmw-wp1381-main-scene.xml',
        'tools/assess_main_scene_new_game_wp1381.py','tools/verify_main_scene_isolation_wp1379.py',
        'tools/prepare_boot_selection_wp1379.py','tools/derive_main_scene_new_game_wp1381.py',
        'scripts/package-physical-video-handoff-wp939.sh','reports/input/wp1381-hardware-package-v1.log'):
        check(ROOT/name)
    result = dict(work_package='WP-1381',version='02.46',diagnostic_only=True,
        final_package=str(final),final_package_bytes=final.stat().st_size,final_package_sha256=digest(final),
        title_id='OMWP00010',fresh_profile='OPENMWPS3-W1379',raw_package_verified=True,
        payloads=398,directories=63,items=461,source_and_package_stage_unchanged=True,
        owner_content_included=False,save_fixture_included=False,
        eboot_sha256=identity['eboot_sha256'],payload_manifest_sha256=identity['payload_manifest_sha256'],
        controlled_game_objects=42,rebuilt_game_objects=3,retained_game_objects=39,
        stage_metadata_note='Frozen stage runtime_tested=false describes the pre-run payload. The same executable passed the previous four display observations.',
        emulator_mono_new_game_dispatch_verified=True,emulator_name_entry_verified=True,
        emulator_starting_ship_framebuffer_verified=True,emulator_checks_passed=50,
        new_game_checkpoint_records=40,first_frame_gpu_progress_retained=True,
        stereo_retested_on_this_image=True,intro_movie_playback_validated=False,
        physical_ps3_evidence=False,hardware_freeze_resolved=False,hardware_fps_verified=False,
        full_chargen_accepted=False,production_baseline_promoted=False,checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'},indent=2))


if __name__ == '__main__': main()
