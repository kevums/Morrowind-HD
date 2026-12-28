#!/usr/bin/env python3
"""Add empty-scope and late-weapon gates to the shared closed-game routing report."""
import argparse
import json
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--routing-report', type=Path, required=True)
    parser.add_argument('--mode', choices=('empty', 'delayed-weapon'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    base = json.loads(args.routing_report.read_bytes())
    for p, h in base['checked_files_sha256'].items():
        if sha(Path(p)) != h: raise RuntimeError('Closed evidence changed: ' + p)
    evidence = Path(base['candidate'])
    runner = json.loads((evidence / 'wp1310-runner-result.json').read_bytes())
    if not all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored')):
        raise RuntimeError('Expected closed, restored game evidence')
    text = (evidence / 'TTY.log').read_text(errors='strict')
    empty = records(text, 'OPENMW_PS3_FIRST_PERSON_EMPTY_BIN')
    hand_rows = base['first_person_rows']
    active = [r for r in hand_rows if int(r['hand_bins']) > 0]
    nonempty = [r for r in active if int(r['color_leaves']) > 0 or int(r['depth_leaves']) > 0]
    snapshot_only = [r for r in hand_rows if r['hand_bins'] == '0' and r['snapshots'] == '1']
    checks = dict(shared_scene_routing_passed=base['sampled_callback_routing_passed'],
        empty_hand_bypass_observed=len(empty) == 8 and all(r.get('skipped') == '1' and r.get('bin') == '12'
            and int(r.get('frame', 0)) > 0 for r in empty),
        empty_scopes_avoided=bool(snapshot_only) and all(r['color_leaves'] == r['depth_leaves'] == '0'
            and r['aborted'] == '0' for r in snapshot_only),
        no_empty_scope_logged_as_active=all(int(r['color_leaves']) > 0 and int(r['depth_leaves']) > 0 for r in active))
    hand_lines, first_capture_line = [], None
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith('OPENMW_PS3_FIRST_PERSON_EXTRACTION '):
            r = records(line, 'OPENMW_PS3_FIRST_PERSON_EXTRACTION')[0]
            if int(r['color_leaves']) > 0: hand_lines.append(number)
        elif line.startswith('OPENMW_PS3_WP1324_LATE_READBACK '):
            if records(line, 'OPENMW_PS3_WP1324_LATE_READBACK')[0]['ordinal'] == '1':
                first_capture_line = number
    if args.mode == 'empty':
        checks.update(no_hand_draws_requested=not runner.get('draw_weapon_input_requested', False),
            no_hand_attachment_scopes=not active and not nonempty)
    else:
        pad = (evidence / 'idle-pad.out').read_text()
        checks.update(delayed_draw_requested=runner.get('draw_weapon_after_later_capture_requested') is True,
            delayed_draw_sent='readiness=openmw_ps3_wp1324_later_1.txt' in pad and 'WP1330_DRAW_BUTTON released=1' in pad,
            hand_evidence_after_first_later_capture=bool(hand_lines) and first_capture_line is not None
                and min(hand_lines) > first_capture_line,
            full_late_hand_trace_budget=len(nonempty) == 32,
            seven_leaf_color_and_depth_passes=bool(nonempty) and all(
                r['color_leaves'] == r['depth_leaves'] == '7' and r['hand_bins'] == r['snapshots'] == '1'
                and r['aborted'] == r['unsupported'] == '0' for r in nonempty))
    report = dict(work_package='WP-1331', mode=args.mode, routing_report=str(args.routing_report.resolve()),
        routing_report_sha256=sha(args.routing_report), evidence=str(evidence),
        checks=checks, optimization_and_routing_passed=all(checks.values()), empty_hand_records=empty,
        snapshot_only_rows=len(snapshot_only), active_hand_rows=len(active), nonempty_hand_rows=len(nonempty),
        first_later_capture_tty_line=first_capture_line, nonempty_hand_tty_lines=hand_lines,
        assessor_sha256=sha(Path(__file__)), visual_review_required=True,
        gpu_memory_savings_claimed=False, opaque_snapshot_retained=True,
        frame_rate_targets_proven=False, physical_ps3_evidence=False, hardware_package_promoted=False)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1331_EMPTY_HAND_GAME_ASSESSMENT mode=' + args.mode + ' passed='
        + str(report['optimization_and_routing_passed']) + ' nonempty_hand_rows=' + str(len(nonempty)))


if __name__ == '__main__':
    main()
