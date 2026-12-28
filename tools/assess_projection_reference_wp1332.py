#!/usr/bin/env python3
"""Check a closed mono projection diagnostic against the pinned desktop roof edge."""
import argparse
import json
import math
from pathlib import Path

from PIL import Image
from assess_additive_particle_fog_wp1319 import sha

ROOT = Path(__file__).resolve().parents[1]


def roof_edge(path, threshold):
    # Preselected static sloping roof above the chimney and held weapon.
    # Two sky-color thresholds independently identify the same silhouette.
    with Image.open(path) as source:
        if source.size != (1280, 720): raise ValueError('Expected 1280x720')
        im = source.convert('RGB')
        return [max(x for x in range(700, 1100)
                    if im.getpixel((x, y))[2] - im.getpixel((x, y))[0] > threshold
                    and im.getpixel((x, y))[2] > 130) for y in range(80, 121)]


def fit(reference, candidate):
    center = 640
    scale = sum((x-center)*(y-center) for x, y in zip(reference, candidate)) / sum((x-center)**2 for x in reference)
    errors = [y - (center + (x-center)*scale) for x, y in zip(reference, candidate)]
    return dict(horizontal_scale=scale, rms_error_pixels=math.sqrt(sum(e*e for e in errors)/len(errors)),
                max_error_pixels=max(abs(e) for e in errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = sha(path)
        if expected is not None and value != expected: raise ValueError('Changed input: '+str(path))
        checked[str(path)] = value
        return path
    def read(path):
        return json.loads(check(path).read_bytes())
    desktop = ROOT / 'artifacts/diagnostics/wp1332-desktop-hand-reference-v1'
    collected = read(desktop / 'capture-result.json')
    assert collected['selected_desktop_stopped'] and not collected['changed_inputs'] and not collected['failure']
    assert 'Revision: f4bec41444' in collected['openmw_version']
    for p, h in collected['input_sha256'].items(): check(p, h)
    check(desktop / 'hands.trace', collected['trace_sha256'])
    output = check(desktop / 'capture.out').read_text()
    assert 'WP1332_REFERENCE_READY stance=1 weapon=iron dagger race=dark elf' in output
    assert 'Rendered 390 frames' in check(desktop / 'replay.txt').read_text()
    snapshots = check(desktop / 'snapshots.txt').read_text()
    # The headless replay reports two tiny initialization drawable resize warnings.
    # Keep them visible; acceptance concerns the independently inspected 720p frames.
    resize_warnings = [line for line in snapshots.splitlines() if line.startswith('error:')]
    assert resize_warnings == ['error: drawable failed to resize: expected 32x32, got 120x32'] * 2
    reference = check(desktop / 'frame-0001951667.png')
    old = check(ROOT / 'reports/runtime/wp1331-late-hands-candidate-rpcs3-0001/openmw_ps3_wp1324_later_3.ppm')
    base = read(args.routing_report)
    for p, h in base['checked_files_sha256'].items(): check(p, h)
    evidence = Path(base['candidate'])
    runner = read(evidence / 'wp1310-runner-result.json')
    assert all(runner[k] for k in ('runtime_stopped','runtime_collected','input_state_restored'))
    stage = ROOT / 'artifacts/diagnostics/wp1332-projection-candidate-rpcs3-v1'
    staged = read(stage / 'result.json')
    dimensions = staged['projection_resolution_diagnostic']
    assert staged['work_package'] == runner['work_package'] == 'WP-1332-NEARBY-TOWN'
    assert staged['eboot_sha256'] == runner['expected_eboot_sha256'] == 'fcdb48e98d858cb5a6f7a9fc77087efe65643b9a95e1d53d76ebc8762727a071'
    settings = check(stage / 'stage/USRDIR/config/openmw/settings.cfg', dimensions['settings_sha256'])
    before = check(ROOT / 'artifacts/diagnostics/wp1331-late-hands-candidate-rpcs3-v1/stage/USRDIR/config/openmw/settings.cfg', dimensions['input_settings_sha256'])
    assert settings.read_bytes() == before.read_bytes() + b'\n[Video]\nresolution x = 1280\nresolution y = 720\n'
    candidate = check(evidence / 'openmw_ps3_wp1324_later_3.ppm')
    rows = []
    for threshold in (20, 30):
        ref, previous, current = [roof_edge(p, threshold) for p in (reference, old, candidate)]
        rows.append(dict(sky_blue_minus_red_threshold=threshold, reference_x=ref, old_x=previous, candidate_x=current,
                         old_fit=fit(ref, previous), candidate_fit=fit(ref, current)))
    checks = dict(shared_scene_and_hands=base['sampled_callback_routing_passed'], unchanged_executable=True,
        only_video_dimensions_changed=True, old_four_three_expansion_observed=all(
            abs(r['old_fit']['horizontal_scale']-4/3)<0.003 and r['old_fit']['rms_error_pixels']<1.5 for r in rows),
        candidate_matches_reference_scale=all(abs(r['candidate_fit']['horizontal_scale']-1)<0.005
            and r['candidate_fit']['rms_error_pixels']<1.5 for r in rows),
        thresholds_agree=all(rows[0][key] == rows[1][key] for key in ('reference_x','old_x','candidate_x')))
    check(Path(__file__))
    report = dict(work_package='WP-1332', checks=checks, projection_diagnostic_passed=all(checks.values()),
        evidence=str(evidence), routing_report=str(args.routing_report.resolve()),
        desktop=str(desktop), roi=dict(x_start=700,x_end_exclusive=1100,y_start=80,y_end_exclusive=121,center_x=640),
        measurements=rows, desktop_initialization_resize_warnings=resize_warnings,
        interpretation='Two video settings test the projection aspect independently of native executable changes.',
        full_pose_fidelity_accepted=False, close_wall_test_completed=False, production_fix_implemented=False,
        stereo_gameplay_accepted=False, frame_rate_targets_proven=False, physical_ps3_evidence=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1332_PROJECTION_REFERENCE passed='+str(report['projection_diagnostic_passed']))
    print(json.dumps([dict(old=r['old_fit'],candidate=r['candidate_fit']) for r in rows]))


if __name__ == '__main__':
    main()
