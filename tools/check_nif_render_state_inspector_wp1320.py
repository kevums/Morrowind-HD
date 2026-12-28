#!/usr/bin/env python3
"""Check the host inspector against independent synthetic NIF fixtures."""
import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

import create_minimal_nif_triangle as triangle


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspector', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    binary = args.inspector.resolve(strict=True)
    output = args.output_root.resolve()
    output.mkdir(parents=True, exist_ok=False)
    original = triangle.build_minimal_nif_triangle()
    triangle.parse_minimal_nif_triangle(original)
    one_slot = output / 'openmw-one-slot.nif'
    one_slot.write_bytes(original)
    one_slot_result = subprocess.run([str(binary), str(one_slot)], capture_output=True, timeout=60)
    assert one_slot_result.returncode != 0 and one_slot_result.stdout == b''
    assert b'Block index is too high' in one_slot_result.stderr, one_slot_result.stderr
    # OpenMW accepts the encoder's one-slot texturing property. The pinned
    # nifly decoder unconditionally reads five slots, so use an equivalent
    # five-slot fixture with the four additional texture slots disabled.
    property_body = triangle.texturing_property_body()
    property_prefix = triangle.object_net_body('') + struct.pack('<HII', 0, 2, 1)
    assert property_body.startswith(property_prefix) and original.count(property_body) == 1
    five_slot_property = (triangle.object_net_body('') + struct.pack('<HII', 0, 2, 5)
                          + property_body[len(property_prefix):] + struct.pack('<4i', 0, 0, 0, 0))
    original = original.replace(property_body, five_slot_property, 1)
    prefix = triangle.skeleton.sized_string('NiTriShape') + triangle.object_net_body(triangle.SHAPE_NAME)
    assert original.count(prefix) == 1
    offset = original.index(prefix) + len(prefix)
    assert original[offset:offset + 2] == b'\0\0'
    hidden = original[:offset] + struct.pack('<H', 1) + original[offset + 2:]
    uv_block = struct.pack('<Hi', 1, 1) + b''.join(struct.pack('<2f', *uv) for uv in triangle.UVS)
    assert original.count(uv_block) == 1
    no_uv = original.replace(uv_block, struct.pack('<Hi', 0, 0), 1)
    records = []
    binary_sha = digest(binary)
    for name, content, flags, uvs in [
        ('visible', original, 0, 3), ('hidden', hidden, 1, 3), ('no-uv', no_uv, 0, 0)
    ]:
        source = output / (name + '.nif')
        source.write_bytes(content)
        result = subprocess.run([str(binary), str(source)], capture_output=True, timeout=60)
        assert result.returncode == 0, result.stderr
        parsed = json.loads(result.stdout)
        shapes = [b for b in parsed['blocks'] if b['type'] == 'NiTriShape']
        assert parsed['block_count'] == 4 and len(shapes) == 1
        shape = shapes[0]
        for field, expected in {'vertices': 3, 'normals': 3, 'uvs': uvs, 'colors': 3,
                                'triangles': 1, 'flags': flags}.items():
            assert shape[field] == expected, (name, field, shape[field], expected)
        (output / (name + '.json')).write_bytes(result.stdout)
        records.append({'fixture': name, 'source_sha256': digest(source), 'passed': True})
    invalid = output / 'invalid.nif'
    invalid.write_bytes(b'This is deliberately not a NIF file.\n')
    result = subprocess.run([str(binary), str(invalid)], capture_output=True, timeout=60)
    assert result.returncode != 0 and result.stdout == b'', (result.returncode, result.stdout)
    assert digest(binary) == binary_sha
    report = {'work_package': 'WP-1320', 'inspector_sha256': binary_sha,
              'fixtures': records, 'invalid_header_rejected_without_json': True,
              'synthetic_texture_slots': 5,
              'one_slot_nifly_decoder_limitation_observed': True,
              'all_checks_passed': True}
    (output / 'result.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1320_NIF_INSPECTOR_CHECKS_PASS')


if __name__ == '__main__':
    main()
