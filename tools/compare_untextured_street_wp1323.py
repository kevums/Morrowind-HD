#!/usr/bin/env python3
"""Replace only proven missing-UV rejections in the original closed street comparison."""
import argparse
import copy
import json
from collections import Counter
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha
from compare_live_cache_town_wp1314 import load
from compare_transparent_street_wp1315 import reject_counts

EXPECTED_SHA = 'bb3a6146118341ad331946d657b8ade3224881c42371f3af3c4ad63311e37c29'
OLD_GATE = 'only_original_rejections_after_callback_removal'
NEW_GATE = 'only_proven_untextured_rejections_removed'


def verify_transition(expected, frames, rejected, observed):
    if len(expected) != 16 or len(frames) != 16 or len({r['frame'] for r in frames}) != 16:
        raise ValueError('Expected the original sixteen-frame comparison')
    if not 1 <= len(observed) <= 4 or [r.get('ordinal') for r in observed] != [str(i + 1) for i in range(len(observed))]:
        raise ValueError('Missing or malformed bounded submission proof')
    main_frames = {r['frame'] for r in frames}
    if len({r.get('drawable') for r in observed}) != 1 or any(
        r.get('schema') != '1' or r.get('sha') != EXPECTED_SHA or r.get('status') != '0'
        or r.get('accepted') != '1' or r.get('submitted') != '1' or r.get('resource_skips') != '0'
        or r.get('vertices') != '24' or r.get('indices') != '36' or r.get('uv') != '0'
        or r.get('name') != 'Tri_Box02' or r.get('drawable') in (None, '0x0', '(nil)')
        or r.get('frame') not in main_frames for r in observed):
        raise ValueError('Submission does not prove the captured missing-UV contract')
    submitted = Counter(r['frame'] for r in observed)
    if any(n != 1 for n in submitted.values()):
        raise ValueError('Duplicate frame proof')
    adjusted, transitions = [], []
    for frame, original in zip(frames, expected):
        counts = dict(original)
        removed = counts.pop('13', 0)
        actual_rows = [r for r in rejected if r['sample'] == frame['sample']]
        if len({r['reason'] for r in actual_rows}) != len(actual_rows):
            raise ValueError('Duplicate rejection census entries')
        actual = {r['reason']: int(r['count']) for r in actual_rows}
        if removed != submitted[frame['frame']] or actual != counts or int(frame['rejected']) != sum(counts.values()):
            raise ValueError('Rejection change is not exactly accounted for by the native submission')
        adjusted.append(counts)
        if removed:
            transitions.append({'frame': frame['frame'], 'sample': frame['sample'],
                'removed_missing_uv_rejections': removed, 'verified_native_submissions': submitted[frame['frame']]})
    return adjusted, transitions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--comparison', type=Path, required=True)
    parser.add_argument('--rejection-control', type=Path, required=True)
    parser.add_argument('--shader-capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    original = json.loads(args.comparison.read_bytes())
    if original.get('work_package') != 'WP-1315' or set(original['render_checks']) != {
        'sixteen_distinct_main_frames_each', 'single_traversal_bin_once_per_main',
        'consecutive_samples_submit_transparent_leaves', 'terrain_water_sky_retained',
        'original_other_draw_floor_retained', 'no_lowering_skips', OLD_GATE, 'eighth_main_frame_captured'} \
        or len(original['comparison_checks']) != 8 or not all(original['comparison_checks'].values()) \
        or not all(v for k, v in original['render_checks'].items() if k != OLD_GATE):
        raise ValueError('An unrelated original street gate failed')
    before, after = load(Path(original['baseline'])), load(Path(original['candidate']))
    for run, side in ((before, 'before'), (after, 'after')):
        if not all(run['runner'].get(k) is True for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored')) \
            or run['hashes'] != original[side]['hashes']:
            raise ValueError('Expected identical closed and restored evidence')
    expected = []
    for frame in before['main']:
        counts = reject_counts(before, frame['sample'])
        counts['2'] = counts.get('2', 0) - 1
        expected.append({k: v for k, v in counts.items() if v})
    if expected != original['expected_remaining_rejections_by_main_sample'] \
        or after['main'] != original['candidate_main_passes'] or after['rejections'] != original['candidate_rejections']:
        raise ValueError('Original per-frame comparison changed')
    # WP1315 exhausted its old detail limit before the late missing-UV leaf.
    # WP1321 preserves that exact rejection cadence and captures its identity.
    control = json.loads(args.rejection_control.read_bytes())
    capture = json.loads(args.shader_capture.read_bytes())
    if control.get('sampled_transparent_routing_passed') is not True or any(
        len(control.get(k, {})) != 8 or not all(control[k].values()) for k in ('comparison_checks', 'render_checks')) \
        or control['expected_remaining_rejections_by_main_sample'] != expected:
        raise ValueError('Rejection control must preserve every original gate and per-frame rejection count')
    control_run = load(Path(control['candidate']))
    if not all(control_run['runner'].get(k) is True for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored')) \
        or control_run['hashes'] != control['after']['hashes'] or control_run['main'] != control['candidate_main_passes'] \
        or len(control_run['main']) != 16 or any(reject_counts(control_run, f['sample']) != e
            for f, e in zip(control_run['main'], expected)):
        raise ValueError('Closed rejection control no longer matches the original comparison')
    control_tty = Path(control['candidate']) / 'TTY.log'
    if capture.get('tty_sha256') != sha(control_tty) or capture.get('host_reconstructed_program_sha256') != EXPECTED_SHA:
        raise ValueError('Missing-UV source capture does not identify this control')
    missing = [r for r in records(control_tty.read_text(errors='strict'), 'OPENMW_PS3_WP1299_REJECTED_LEAF')
        if r.get('reason') == '13']
    if len(missing) != 1 or missing[0].get('name') != 'Tri_Box02' or missing[0].get('positions') != '24' \
        or missing[0].get('drawable') != capture.get('drawable') or int(missing[0]['frame']) != capture.get('frame'):
        raise ValueError('Rejection control does not identify the captured missing-UV shape')
    tty = Path(original['candidate']) / 'TTY.log'
    text = tty.read_text(errors='strict')
    observed = records(text, 'OPENMW_PS3_WP1322_UNTEXTURED_RESULT')
    adjusted, transitions = verify_transition(expected, after['main'], after['rejections'], observed)
    if any(r.get('reason') == '13' for r in records(text, 'OPENMW_PS3_WP1299_REJECTED_LEAF')):
        raise ValueError('Missing-UV rejection remains in candidate detail')
    report = copy.deepcopy(original)
    report.update(work_package='WP-1323', source_comparison=str(args.comparison),
        source_comparison_sha256=sha(args.comparison), original_exact_rejection_gate_passed=original['render_checks'][OLD_GATE],
        original_render_checks=original['render_checks'], original_expected_rejections=expected,
        expected_remaining_rejections_by_main_sample=adjusted, proven_rejection_transitions=transitions,
        untextured_submission_proof=observed, source_tty_sha256=sha(tty),
        rejection_identity_control=str(args.rejection_control), rejection_identity_control_sha256=sha(args.rejection_control),
        shader_capture=str(args.shader_capture), shader_capture_sha256=sha(args.shader_capture),
        original_rejection_cadence_preserved_by_identity_control=True)
    del report['render_checks'][OLD_GATE]
    report['render_checks'][NEW_GATE] = True
    report['sampled_transparent_routing_passed'] = True
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1323_STREET_COMPARISON_PASS exact_native_replacements=' + str(len(transitions)) + ' other_gates_unchanged=1')


if __name__ == '__main__':
    main()
