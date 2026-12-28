#!/usr/bin/env python3
"""Require the native resolution fix to work without a settings-file workaround."""
import argparse
import json
import re
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records,sha
from assess_projection_reference_wp1332 import roof_edge,fit

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report',type=Path,required=True)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(p,h=None):
        p = Path(p).resolve(strict=True)
        actual = sha(p)
        if h is not None and actual!=h: raise ValueError('Changed evidence: '+str(p))
        checked[str(p)] = actual
        return p
    def read(p): return json.loads(check(p).read_bytes())
    base = read(args.routing_report)
    for p,h in base['checked_files_sha256'].items(): check(p,h)
    native = read(ROOT/'reports/renderer/wp1332-native-candidate-verification.json')
    assert native['verification_passed'] and native['protected_originals_unchanged']==40
    evidence = Path(base['candidate'])
    runner = read(evidence/'wp1310-runner-result.json')
    assert all(runner[k] for k in ('runtime_stopped','runtime_collected','input_state_restored'))
    staged = read(args.stage/'result.json')
    assert staged['work_package']==runner['work_package']=='WP-1332-NEARBY-TOWN'
    assert staged['eboot_sha256']==runner['expected_eboot_sha256']
    native_eboot = [h for p,h in native['checked_files_sha256'].items()
                   if p.endswith('/wp1332-window-resolution-nativepack-v1/EBOOT.BIN')]
    assert native_eboot == [staged['eboot_sha256']]
    check(args.stage/'stage/USRDIR/EBOOT.BIN',runner['expected_eboot_sha256'])
    baseline_settings = check(ROOT/'artifacts/diagnostics/wp1331-late-hands-candidate-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg')
    settings = check(args.stage/'stage/USRDIR/config/openmw/settings.cfg',sha(baseline_settings))
    assert not re.search(r'^\s*resolution [xy]\s*=',settings.read_text(),re.M)
    assert 'projection_resolution_diagnostic' not in staged
    text = check(evidence/'TTY.log').read_text()
    window = [dict(re.findall(r'(\w+)=(\d+)',line.split('OPENMW_PS3_NATIVE_WINDOW_RESOLUTION ',1)[1]))
              for line in text.splitlines() if 'OPENMW_PS3_NATIVE_WINDOW_RESOLUTION ' in line]
    hands = [r for r in base['first_person_rows'] if r['kind']=='hands']
    empty = records(text,'OPENMW_PS3_FIRST_PERSON_EMPTY_BIN')
    late_line = next((i for i,line in enumerate(text.splitlines())
                     if line.startswith('OPENMW_PS3_WP1324_LATE_READBACK ') and 'ordinal=1 ' in line),None)
    # Use parsed fields rather than field order.
    hand_lines = [i for i,line in enumerate(text.splitlines())
                  if line.startswith('OPENMW_PS3_FIRST_PERSON_EXTRACTION ') and records(line,'OPENMW_PS3_FIRST_PERSON_EXTRACTION')[0].get('kind')=='hands']
    reference = check(ROOT/'artifacts/diagnostics/wp1332-desktop-hand-reference-v1/frame-0001951667.png')
    candidate = check(evidence/'openmw_ps3_wp1324_later_3.ppm')
    measured = [dict(threshold=t,**fit(roof_edge(reference,t),roof_edge(candidate,t))) for t in (20,30)]
    checks = dict(shared_scene_and_hand_routing=base['sampled_callback_routing_passed'],
        original_settings_without_resolution_override=True,
        native_resolution_sync=len(window)==1 and window[0].get('logical_width')=='1280'
            and window[0].get('logical_height')=='720' and int(window[0].get('requested_height','0'))>0
            and int(window[0].get('requested_width','0'))/int(window[0].get('requested_height','1'))==4/3,
        matches_desktop_projection=all(abs(r['horizontal_scale']-1)<0.005 and r['rms_error_pixels']<1.5 for r in measured),
        empty_bypass_retained=len(empty)==8 and all(r['skipped']=='1' for r in empty),
        full_nonempty_hand_budget=len(hands)==32 and all(r['color_leaves']==r['depth_leaves']=='7'
            and r['hand_bins']==r['snapshots']=='1' and r['aborted']==r['unsupported']=='0' for r in hands),
        delayed_draw=runner.get('draw_weapon_after_later_capture_requested') is True and bool(hand_lines)
            and late_line is not None and min(hand_lines)>late_line)
    check(Path(__file__))
    check(ROOT/'tools/assess_projection_reference_wp1332.py')
    report = dict(work_package='WP-1332',checks=checks,native_window_game_passed=all(checks.values()),
        evidence=str(evidence),native_window_records=window,roof_measurements=measured,
        production_fix_implemented=True,mono_projection_accepted=checks['matches_desktop_projection'],
        full_pose_fidelity_accepted=False,close_wall_test_completed=False,stereo_gameplay_accepted=False,
        frame_rate_targets_proven=False,physical_ps3_evidence=False,hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1332_NATIVE_WINDOW_GAME passed='+str(report['native_window_game_passed']))
    print(json.dumps(measured))


if __name__=='__main__': main()
