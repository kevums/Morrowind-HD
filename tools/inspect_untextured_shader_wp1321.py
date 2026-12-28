#!/usr/bin/env python3
"""Decode a closed missing-UV shader capture without changing native admission."""
import argparse
import io
import json
from pathlib import Path

from inspect_particle_shaders_wp1318 import STAGES, fields, final_source, sha


def parse_capture(raw):
    if len(raw) > 1056768:
        raise ValueError('Capture exceeds bounded source and metadata budget')
    stream = io.BytesIO(raw)
    header = fields(stream.readline(4096), 'OPENMW_PS3_WP1321_SHADER_CAPTURE')
    if header.get('schema') != '1' or header.get('kind') != 'untextured' \
            or header.get('source_mode') != 'CapturedCompatibility':
        raise ValueError('Unexpected capture schema')
    count = int(header['shaders'])
    if not 0 < count <= 8 or int(header['frame']) <= 0:
        raise ValueError('Invalid capture counts')
    description, shaders, total = [], [], 0
    for index in range(count):
        row = fields(stream.readline(4096), 'SHADER')
        source_size, define_size = int(row['source_bytes']), int(row['define_bytes'])
        if row.get('index') != str(index) or row.get('stage') not in STAGES \
                or not 0 < source_size <= 1048576 or not 0 <= define_size <= 65536:
            raise ValueError('Invalid shader metadata')
        total += source_size + define_size
        if total > 1048576:
            raise ValueError('Program source budget exceeded')
        source, defines = stream.read(source_size), stream.read(define_size)
        if len(source) != source_size or len(defines) != define_size or stream.read(1) != b'\n' \
                or sha(source) != row.get('source_sha') or sha(defines) != row.get('define_sha'):
            raise ValueError('Shader payload integrity failure')
        final = final_source(source, defines)
        stage = STAGES[row['stage']]
        description.append({'sha256': sha(final), 'stage': stage})
        shaders.append({'index': index, 'stage': stage, 'source_bytes': source_size,
                        'define_bytes': define_size, 'source_sha256': sha(source),
                        'define_sha256': sha(defines), 'final_source_sha256': sha(final),
                        'raw_source': source.decode('utf-8'), 'define_string': defines.decode('utf-8')})
    footer = fields(stream.readline(4096), 'END')
    if footer != {'shaders': str(count), 'bytes': str(total)} or stream.read():
        raise ValueError('Incomplete capture or trailing data')
    return {'capture_sha256': sha(raw), 'capture_bytes': len(raw), 'frame': int(header['frame']),
            'drawable': header['drawable'], 'shader_bytes': total,
            'host_reconstructed_program_sha256': sha(json.dumps(description, separators=(',', ':')).encode()),
            'native_program_mapping_observed': False, 'shaders': shaders}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    runner = json.loads((args.evidence / 'wp1310-runner-result.json').read_bytes())
    for key in ['runtime_stopped', 'input_state_restored', 'temporary_profile_removed',
                'runtime_collected', 'untextured_shader_capture_requested']:
        if runner.get(key) is not True:
            raise ValueError('Closed capture prerequisite failed: ' + key)
    tty = (args.evidence / 'TTY.log').read_bytes()
    results = [fields(line + b'\n', 'OPENMW_PS3_WP1321_SHADER_CAPTURE_RESULT')
               for line in tty.splitlines() if line.startswith(b'OPENMW_PS3_WP1321_SHADER_CAPTURE_RESULT ')]
    if len(results) != 1 or results[0].get('complete') != '1' or results[0].get('valid') != '1':
        raise ValueError('Expected one completed native source capture')
    result = parse_capture((args.evidence / 'openmw_ps3_wp1321_untextured.shaderbin').read_bytes())
    observation = results[0]
    if int(observation['frame']) != result['frame'] or observation['drawable'] != result['drawable'] \
            or int(observation['shaders']) != len(result['shaders']) \
            or int(observation['bytes']) != result['shader_bytes']:
        raise ValueError('Capture and closed TTY identities differ')
    result.update(work_package='WP-1321', tty_sha256=sha(tty), native_renderer_admission_changed=False)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print('WP1321_UNTEXTURED_CAPTURE_PASS sha256=' + result['host_reconstructed_program_sha256'])


if __name__ == '__main__':
    main()
