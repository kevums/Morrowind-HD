#!/usr/bin/env python3
"""Join closed missing-UV source/state and debug-queue observations to rejected leaves."""
import argparse
import json
import math
from pathlib import Path

from assess_additive_particle_fog_wp1319 import records, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    capture = json.loads(args.capture.read_bytes())
    runner = json.loads((args.evidence / 'wp1310-runner-result.json').read_bytes())
    if not all(runner.get(k) is True for k in ['runtime_stopped', 'runtime_collected', 'input_state_restored']):
        raise ValueError('Expected closed, restored evidence')
    tty_path = args.evidence / 'TTY.log'
    if sha(tty_path) != capture['tty_sha256']:
        raise ValueError('Capture and evidence identities differ')
    text = tty_path.read_text(errors='strict')
    rejected = records(text, 'OPENMW_PS3_WP1299_REJECTED_LEAF')
    state = records(text, 'OPENMW_PS3_WP1321_UNTEXTURED_STATE')
    colors = records(text, 'OPENMW_PS3_WP1321_MATERIAL_COLOR')
    params = records(text, 'OPENMW_PS3_WP1321_MATERIAL_PARAMS')
    textures = records(text, 'OPENMW_PS3_WP1321_UNTEXTURED_TEXTURE')
    matrices = records(text, 'OPENMW_PS3_WP1321_TEXTURE_MATRIX')
    parents = records(text, 'OPENMW_PS3_WP1321_UNTEXTURED_PARENT')
    debug = records(text, 'OPENMW_PS3_WP1321_DEBUG_QUEUE')
    if len(state) != 1 or len(textures) != 1 or len(params) != 1 or len(colors) != 4 or not parents:
        raise ValueError('Incomplete bounded untextured state capture')
    s = state[0]
    if s['drawable'] != capture['drawable'] or int(s['frame']) != capture['frame'] \
            or not any(r['reason'] == '13' and r['drawable'] == s['drawable'] and r['frame'] == s['frame']
                       and r['name'] == 'Tri_Box02' for r in rejected):
        raise ValueError('Untextured capture does not identify the rejected leaf')
    if [c['name'] for c in colors] != ['ambient', 'diffuse', 'emission', 'specular'] \
            or not all(math.isfinite(float(c[key])) for c in colors for key in ['r', 'g', 'b', 'a']) \
            or not math.isfinite(float(params[0]['shininess'])):
        raise ValueError('Invalid material values')
    if parents[0]['node'] != s['drawable'] or parents[0]['name'] != 'Tri_Box02' \
            or [int(p['level']) for p in parents] != list(range(len(parents))) or len(parents) > 16:
        raise ValueError('Invalid bounded parent chain')
    expected_matrix_rows = 4 if textures[0]['texmat_present'] == '1' else 0
    if len(matrices) != expected_matrix_rows or [int(m['row']) for m in matrices] != list(range(expected_matrix_rows)) \
            or not all(math.isfinite(float(m[k])) for m in matrices for k in ['a', 'b', 'c', 'd']):
        raise ValueError('Missing or unexpected texture matrix')
    if len(debug) != 2 or len({d['drawable'] for d in debug}) != 2:
        raise ValueError('Expected both debug buffer observations')
    for d in debug:
        if not any(r['reason'] == '6' and r['class'] == 'DebugCustomDraw'
                   and r['drawable'] == d['drawable'] and r['frame'] == d['frame'] for r in rejected):
            raise ValueError('Debug observation does not identify a rejected buffer')
        if any(int(d[k]) < 0 for k in ['shapes', 'line_geometry', 'line_vertices', 'line_primitives', 'line_indices']):
            raise ValueError('Invalid debug queue count')
    report = {'work_package': 'WP-1321', 'evidence': str(args.evidence), 'tty_sha256': sha(tty_path),
              'capture': str(args.capture), 'capture_sha256': sha(args.capture),
              'untextured_state': s, 'material_colors': colors, 'material_parameters': params[0],
              'texture': textures[0], 'texture_matrix': matrices, 'parent_chain': parents, 'debug_queues': debug,
              'all_observations_joined_to_rejected_leaves': True,
              'both_observed_debug_queues_empty': all(d['shapes'] == '0' and d['line_geometry'] == '1'
                  and d['line_vertices'] == '0' and d['line_indices'] == '0' for d in debug),
              'debug_queues_always_empty_proven': False,
              'untextured_program_host_sha256': capture['host_reconstructed_program_sha256'],
              'native_renderer_admission_changed': False, 'all_nearby_rendering_accepted': False,
              'physical_ps3_evidence': False, 'hardware_package_promoted': False}
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1321_REJECTED_CONTRACT_JOIN_PASS')


if __name__ == '__main__':
    main()
