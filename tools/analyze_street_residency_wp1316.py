#!/usr/bin/env python3
"""Describe retirement/cache events in closed street runs without inferring FPS."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def inspect(directory):
    runner_path = directory / 'wp1310-runner-result.json'
    runner = json.loads(runner_path.read_text(encoding='utf-8'))
    if runner.get('runtime_stopped') is not True:
        raise ValueError('Evidence must be closed before reading TTY.log')
    tty = directory / 'TTY.log'
    text = tty.read_text(encoding='utf-8', errors='replace')
    markers = {
        'updates': 'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE',
        'references': 'OPENMW_PS3_EXTERIOR_RESIDENCY_REFERENCE',
        'heap': 'OPENMW_PS3_WP1313_EXTERIOR_HEAP',
        'timing': 'OPENMW_PS3_WP1211_WORLD_PHASE_TIMING',
        'capture': 'OPENMW_PS3_WP1298_NEARBY_READBACK',
    }
    events = {key: [] for key in markers}
    for line_number, line in enumerate(text.splitlines(), 1):
        for key, marker in markers.items():
            if line.startswith(marker + ' '):
                row = dict(re.findall(r'(\w+)=(.*?)(?= \w+=|$)', line))
                row['line'] = line_number
                events[key].append(row)
                break
    updates = events['updates']
    if not updates:
        raise ValueError('Missing residency observations')
    retirements = []
    for event in events['references']:
        if event.get('event') != 'retire':
            continue
        previous = next((row for row in reversed(updates) if row['line'] < event['line']), None)
        following = next((row for row in updates if row['line'] > event['line']), None)
        retirements.append({'reference': event, 'previous_update': previous, 'following_update': following,
            'timing_samples_after_event': sum(row['line'] > event['line'] for row in events['timing'])})
    cleared = [row for row in updates if int(row['native_geometry_cleared']) or int(row['native_textures_cleared'])]
    timing = events['timing']
    return {
        'directory': str(directory),
        'tty_sha256': hashlib.sha256(tty.read_bytes()).hexdigest(),
        'runner_sha256': hashlib.sha256(runner_path.read_bytes()).hexdigest(),
        'update_count': len(updates), 'activated': sum(int(row['activated']) for row in updates),
        'retired': sum(int(row['retired']) for row in updates),
        'first_memory_blocked': next((row for row in updates if row.get('memory_blocked') == '1'), None),
        'last_update': updates[-1], 'retirement_events': retirements, 'cache_clear_updates': cleared,
        'heap_samples': events['heap'], 'capture': events['capture'],
        'timing_sample_count': len(timing),
        'maximum_sampled_texture_uploads': max((int(row['texture_uploads']) for row in timing), default=0),
        'timing_covers_last_residency_update': bool(timing) and timing[-1]['line'] >= updates[-1]['line'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Report must be new')
    before, after = inspect(args.baseline), inspect(args.candidate)
    report = {
        'work_package': 'WP-1316', 'before': before, 'after': after,
        'retirement_counts_match': before['retired'] == after['retired'],
        'cache_clear_event_counts_match': len(before['cache_clear_updates']) == len(after['cache_clear_updates']),
        'final_resident_delta': int(after['last_update']['residents']) - int(before['last_update']['residents']),
        'first_blocked_resident_delta': int(after['first_memory_blocked']['residents']) -
            int(before['first_memory_blocked']['residents']) if before['first_memory_blocked'] and after['first_memory_blocked'] else None,
        'renderer_caused_residency_delta_proven': False, 'post_retirement_frame_cost_proven': False,
        'physical_ps3_performance_proven': False,
        'interpretation': 'Report event ordering and cache clears separately from rendering changes. '
            'Different AI/retirement events confound final residency comparisons; this does not certify visual or memory correctness.',
    }
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('retirement_counts_match', 'cache_clear_event_counts_match',
        'final_resident_delta', 'first_blocked_resident_delta')}, indent=2))


if __name__ == '__main__':
    main()
