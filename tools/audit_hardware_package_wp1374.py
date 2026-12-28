#!/usr/bin/env python3
"""Independently verify the diagnostic update; make no hardware-fix claim."""
import json
from pathlib import Path

from audit_hardware_package_wp1362 import sfo_strings
from prepare_nearby_hardware_wp1353 import EXCLUDED
from prepare_first_frame_progress_wp1374 import ROOT, digest


def main():
    label='wp1374-v2.44-first-frame-gpu-diagnostic'
    package=ROOT/'artifacts/updates'/label
    source=ROOT/'artifacts/diagnostics/wp1374-first-frame-hardware-v1'
    output=ROOT/'reports/input/wp1374-hardware-package.json'
    assert not output.exists()
    checked={}
    def check(path,expected=None):
        path=Path(path).resolve(strict=True); value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value; return path
    def read(path): return json.loads(check(path).read_bytes())
    identity=read(source/'result.json')
    native=read(ROOT/'reports/renderer/wp1374-first-frame-native-audit-v1.json')
    isolation=read(ROOT/'reports/input/wp1374-isolation-recheck.json')
    visual=read(ROOT/'reports/input/wp1374-menu-visual-v1.json')
    assert identity['version']=='02.44' and identity['diagnostic_only'] and not identity['hardware_freeze_resolved']
    assert native['verification_passed'] and native['import_count']==585
    assert native['rebuilt_game_objects']==1 and native['retained_game_objects']==38
    assert isolation['passed'] and isolation['isolation_exact'] and isolation['executable_sections_unchanged']==5
    assert identity['native_identity_sha256']==native['native_identity_sha256']==isolation['native_identity_sha256']
    assert identity['linked_sha256']==isolation['isolated_sha256']
    check(ROOT/'artifacts/diagnostics/wp1374-first-frame-nativepack-v1/candidate-identity.json',identity['native_identity_sha256'])
    assert visual['framebuffers_inspected'] and visual['mono_menu_accepted'] and visual['frame_packed_menu_accepted'] and visual['sequential_menu_accepted']
    assert not visual['physical_ps3_evidence'] and not visual['hardware_freeze_resolved']
    for mode,profile in (('mono',0),('sequential',3),('frame-packed',2)):
        review_path=ROOT/f'reports/input/wp1374-{mode}-menu-review-v1.json'
        review=read(review_path)
        check(review_path,visual['reviews'][mode]['review_sha256'])
        assert all(review[k] for k in ('closed_and_audited','scoped_log_checks_passed','pixel_fnv_verified',
            'lossless_conversion_verified','first_presentation_checkpoints_verified','gpu_progress_verified','first_flip_completed'))
        assert review['display_profile']==profile and review['eboot_sha256']==identity['eboot_sha256']
        assert not review['physical_ps3_evidence'] and not review['hardware_freeze_resolved']
        for path,value in review['checked_files_sha256'].items():
            # The review was created by Windows after RPCS3 closed.
            normalized='/mnt/f/'+path[3:].replace('\\','/') if path.startswith('F:\\') else path
            check(normalized,value)
        evidence=ROOT/f'reports/runtime/wp1374-{mode}-menu-rpcs3-0001'
        for name,source_name in (
            ('executed-runner.ps1','scripts/run-first-frame-menu-rpcs3-wp1374.ps1'),
            ('executed-helper.py','scripts/wp1374-vgamepad-menu.py'),
            ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
            check(evidence/name,digest(check(ROOT/source_name)))
        check(evidence/'native-menu.png',review['png_sha256'])
        assert review['png_sha256']==visual['reviews'][mode]['png_sha256']
        runtime=read(evidence/'wp1374-first-frame-menu-result.json')
        assert runtime['passed'] and all(runtime['checks'].values())
        assert runtime['eboot_sha256']==identity['eboot_sha256']
        assert runtime['hardware_payload_manifest_sha256']==identity['payload_manifest_sha256']
        audit=read(evidence/'post-run-payload-audit.json')
        assert audit['passed'] and audit['selected_rpcs3_stopped']
        assert (audit['payload_count'],audit['owner_count'])==(398,6)
        check(evidence/'hardware-stage-identity.json',digest(source/'result.json'))
    raw=read(package/'PACKAGE-VERIFICATION.json')
    assert raw['verified'] and (raw['files'],raw['directories'],raw['items'])==(398,63,461)
    assert raw['content_id']=='UP0001-OMWP00010_00-0000000000000000'
    manifest=check(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    check(package/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    names=set()
    for line in manifest.read_text().splitlines():
        value,name=line.split('  ./',1); relative=Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts and name not in names
        names.add(name)
        check(source/'stage'/relative,value); check(package/'stage'/relative,value)
    assert len(names)==398
    for stage in (source/'stage',package/'stage'):
        assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()}==names
        for path in stage.rglob('*'):
            assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
            assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1374of'}
        for name in EXCLUDED: assert not (stage/'USRDIR/openmw'/name).exists()
    strings=sfo_strings((package/'stage/PARAM.SFO').read_bytes())
    assert strings['TITLE_ID']=='OMWP00010' and strings['APP_VER']==strings['VERSION']=='02.44'
    assert strings['CATEGORY']=='HG'
    raw_pkg=check(package/f'openmw-ps3-{label}-update.pkg',raw['raw_package_sha256'])
    final=check(package/f'openmw-ps3-{label}-update.gnpdrm.pkg')
    assert final.stat().st_size==raw_pkg.stat().st_size==raw['package_bytes']
    assert final.read_bytes()[:4]==b'\x7fPKG' and digest(final)!=digest(raw_pkg)
    for name in ('PACKAGE-CONTENTS.txt','SHA256SUMS'): check(package/name)
    for name in ('tools/prepare_first_frame_hardware_wp1374.py','tools/package_first_frame_hardware_wp1374.py',
        'tools/audit_hardware_package_wp1374.py','config/param-openmw-wp1374-first-frame.xml',
        'tools/assess_first_frame_menu_wp1374.py','tools/verify_hardware_isolation_wp1374.py',
        'tools/prepare_boot_selection_wp1374.py',
        'scripts/stage-first-frame-hardware-wp1374.sh','reports/input/wp1374-hardware-package-v1.log'):
        check(ROOT/name)
    result=dict(work_package='WP-1374',version='02.44',diagnostic_only=True,
        final_package=str(final),final_package_bytes=final.stat().st_size,final_package_sha256=digest(final),
        title_id='OMWP00010',fresh_profile='OPENMWPS3-W1374',raw_package_verified=True,
        payloads=398,directories=63,items=461,source_and_package_stage_unchanged=True,
        owner_content_included=False,save_fixture_included=False,
        eboot_sha256=identity['eboot_sha256'],payload_manifest_sha256=identity['payload_manifest_sha256'],
        emulator_mono_menu_verified=True,emulator_frame_packed_menu_verified=True,
        emulator_frame_sequential_menu_verified=True,first_frame_gpu_progress_verified=True,
        persistent_first_present_checkpoints_verified=True,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,hardware_fps_verified=False,full_chargen_accepted=False,
        production_baseline_promoted=False,checked_files_sha256=checked)
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checked_files_sha256'},indent=2))


if __name__=='__main__': main()
