#!/usr/bin/env python3
"""Create an isolated test saved-selection directory from an unchanged source."""
import argparse
import hashlib
import json
from pathlib import Path

from write_ps3_pregame_display_record_wp1209 import rewrite_display, validate_record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--profile', type=int, choices=(0, 1, 2, 3, 4), required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.resolve(strict=True)
    assert source.parent == output.parent and source.name == 'OPENMWPS3-INPUT'
    assert output.name == 'OPENMWPS3-W1417' and not list(output.iterdir())
    record = (source / 'INPUTCFG').read_bytes()
    validate_record(record)
    # Match the existing mono gamepad / no-filter / Balanced fixture, changing
    # only display profile and its CRC. Do not inherit an unrelated Move preset.
    assert record[8:12] == bytes((0, 21, 1, 64))
    names = ('720p60', '1080p30', 'frame-packed-720p30',
             'frame-sequential-720p30', 'side-by-side-1080p30')
    rewritten = rewrite_display(record, names[args.profile], 10)
    sfo = (source / 'PARAM.SFO').read_bytes()
    before, after = b'OPENMWPS3-INPUT\0', b'OPENMWPS3-W1417\0'
    assert len(before) == len(after) and sfo.count(before) == 1
    with (output / 'INPUTCFG').open('xb') as stream:
        stream.write(rewritten)
    with (output / 'PARAM.SFO').open('xb') as stream:
        stream.write(sfo.replace(before, after))
    print(json.dumps(dict(profile=args.profile, depth_step=10,
        source_record_sha256=hashlib.sha256(record).hexdigest(),
        source_sfo_sha256=hashlib.sha256(sfo).hexdigest(),
        selected_record_sha256=hashlib.sha256(rewritten).hexdigest(),
        source_unchanged=(source/'INPUTCFG').read_bytes() == record
            and (source/'PARAM.SFO').read_bytes() == sfo)))


if __name__ == '__main__':
    main()
