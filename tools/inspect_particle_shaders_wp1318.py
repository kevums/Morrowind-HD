#!/usr/bin/env python3
"""Verify closed particle shader captures and reconstruct native program hashes."""
import argparse
import difflib
import hashlib
import io
import json
from pathlib import Path


EXPECTED = {
    'fire': ('f12d9124144400869208e8e94f51552e2220f873221b8a94da9eab1575e571dd', '8'),
    'smoke': ('99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2', '0'),
}
STAGES = {'35633': 'GL_VERTEX_SHADER', '35632': 'GL_FRAGMENT_SHADER',
          '36488': 'GL_TESS_CONTROL_SHADER', '36487': 'GL_TESS_EVALUATION_SHADER',
          '36313': 'GL_GEOMETRY_SHADER', '37305': 'GL_COMPUTE_SHADER'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fields(line, marker):
    if not line.endswith(b'\n') or not line.startswith(marker.encode() + b' '):
        raise ValueError('Missing or truncated ' + marker)
    tokens = line.decode('ascii').rstrip('\n').split(' ')[1:]
    result = {}
    for token in tokens:
        key, separator, value = token.partition('=')
        if not separator or not key or not value or key in result:
            raise ValueError('Invalid metadata field')
        result[key] = value
    return result


def final_source(source, defines):
    # CapturedCompatibility path in OsgProgramPermutation.cpp; operate on bytes
    # so CRLF handling and concatenation match OSG glShaderSource exactly.
    if not defines:
        return source
    source = source.replace(b'\r\n', b' \n')
    previous, version = 0, b''
    while previous < len(source):
        start = previous
        while start < len(source) and source[start] in b' \t':
            start += 1
        endings = [n for n in (source.find(b'\n', start), source.find(b'\r', start)) if n >= 0]
        if not endings:
            break
        end = min(endings)
        if end - start >= 8 and source[start:start + 8] == b'#version':
            version = source[start:end + 1]
            if not version.endswith(b'\n'):
                version += b'\n'
            source = source[:start] + b'// following version spec has been automatically reassigned to start of source list: ' + source[start:]
            break
        previous = end + 1
    return version + defines + source


def parse_capture(raw, kind):
    if len(raw) > 1056768:
        raise ValueError('Capture exceeds bounded source and metadata budget')
    stream = io.BytesIO(raw)
    header = fields(stream.readline(4096), 'OPENMW_PS3_WP1318_SHADER_CAPTURE')
    expected_sha, expected_status = EXPECTED[kind]
    if header.get('schema') != '1' or header.get('kind') != kind \
            or header.get('program_sha') != expected_sha or header.get('mapping_status') != expected_status \
            or header.get('source_mode') != 'CapturedCompatibility':
        raise ValueError('Unexpected program identity or source mode')
    count = int(header['shaders'])
    if not 0 < count <= 8:
        raise ValueError('Invalid shader count')
    shaders, description, total = [], [], 0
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
    reconstructed = sha(json.dumps(description, separators=(',', ':')).encode('ascii'))
    if reconstructed != expected_sha:
        raise ValueError('Reconstructed program differs from live native mapping')
    return {'kind': kind, 'capture_sha256': sha(raw), 'capture_bytes': len(raw),
            'mapping_status': int(expected_status), 'program_sha256': reconstructed,
            'program_identity_reproduced': True, 'shaders': shaders}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    runner_path = args.evidence / 'wp1310-runner-result.json'
    runner = json.loads(runner_path.read_text(encoding='utf-8-sig'))
    for key in ('runtime_stopped', 'input_state_restored', 'temporary_profile_removed',
                'runtime_collected', 'particle_shader_capture_requested'):
        if runner.get(key) is not True:
            raise ValueError('Closed capture prerequisite failed: ' + key)
    tty_path = args.evidence / 'TTY.log'
    tty = tty_path.read_bytes()
    results = [fields(line + b'\n', 'OPENMW_PS3_WP1318_SHADER_CAPTURE_RESULT')
               for line in tty.splitlines() if line.startswith(b'OPENMW_PS3_WP1318_SHADER_CAPTURE_RESULT ')]
    if len(results) != 2 or sorted(row.get('kind') for row in results) != ['fire', 'smoke']:
        raise ValueError('Expected exactly one capture of each live program')
    captures = {}
    for kind in EXPECTED:
        path = args.evidence / ('openmw_ps3_wp1318_particle_' + kind + '.shaderbin')
        capture = parse_capture(path.read_bytes(), kind)
        result = next(row for row in results if row['kind'] == kind)
        if result.get('schema') != '1' or result.get('valid') != '1' or result.get('complete') != '1' \
                or result.get('program_sha') != capture['program_sha256'] \
                or int(result['shaders']) != len(capture['shaders']) \
                or int(result['bytes']) != sum(s['source_bytes'] + s['define_bytes'] for s in capture['shaders']):
            raise ValueError('Live capture result mismatch')
        captures[kind] = capture
    fire, smoke = captures['fire']['shaders'], captures['smoke']['shaders']
    same_stages = [s['stage'] for s in fire] == [s['stage'] for s in smoke]
    differences = []
    if same_stages:
        for f, s in zip(fire, smoke):
            for field in ('raw_source', 'define_string'):
                if f[field] != s[field]:
                    differences.append({'index': f['index'], 'stage': f['stage'], 'field': field,
                        'diff': ''.join(difflib.unified_diff(s[field].splitlines(keepends=True),
                            f[field].splitlines(keepends=True), fromfile='smoke', tofile='fire'))})
    report = {'work_package': 'WP-1318', 'evidence_directory': str(args.evidence),
              'runner_sha256': sha(runner_path.read_bytes()), 'tty_sha256': sha(tty),
              'captures': captures, 'attached_stage_order_matches': same_stages,
              'source_differences': differences, 'capture_integrity_passed': True,
              'shader_mapping_implemented': False, 'visual_correctness_proven': False,
              'hardware_package_promoted': False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode('utf-8'))
    print('WP1318_SHADER_CAPTURE_VERIFIED programs=2 changed_source_fields=' + str(len(differences)))


if __name__ == '__main__':
    main()
