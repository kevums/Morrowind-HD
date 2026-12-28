#!/usr/bin/env python3
"""Summarize CPU-enqueued clear routing from a CLOSED WP1378 observation."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    review = json.loads(args.review.read_bytes())
    assert review['closed_and_audited'] and review['original_runner_passed']
    assert not review['original_failed_checks']
    evidence = Path(review['evidence'])
    path = evidence/'openmw_ps3_w1378_stereo_clear.txt'
    data = path.read_bytes()
    rows = []
    fields = None
    for line in data.decode().splitlines():
        tokens = line.split()
        assert tokens.pop(0) == 'OPENMW_PS3_STEREO_CLEAR'
        pairs = [token.split('=', 1) for token in tokens]
        record = dict(pairs)
        assert len(pairs) == len(record)
        if fields is None:
            fields = set(record)
        assert set(record) == fields
        values = {}
        for key, value in record.items():
            if key.endswith('_writer'):
                values[key] = value
            elif ',' in value:
                values[key] = [int(n, 0) for n in value.split(',')]
            else:
                values[key] = int(value, 0)
        assert values['schema'] == 1 and values['context_match'] == 1
        assert values['known'] == 7
        assert values['suppressed'] == int(bool(values['flags'] & 1) and values['world_draws'] > values['baseline'])
        color0 = values['colors'][0]
        left, right = values['eye_colors']
        eye = 'left' if color0 == left else 'right' if color0 == right else 'other'
        x, y, width, height = values['scissor']
        surface_width, surface_height = values['surface']
        overlap_width = max(0, min(x+width, surface_width)-x)
        overlap_height = max(0, min(y+height, surface_height)-y)
        values['derived'] = dict(selected_color0_eye=eye,
            scissor_surface_overlap_pixels=overlap_width*overlap_height,
            color_requested=bool(values['gl_mask'] & 0x4000),
            depth_requested=bool(values['gl_mask'] & 0x100),
            stencil_requested=bool(values['gl_mask'] & 0x400),
            flags={name:bool(values['flags'] & bit) for bit,name in (
                (1,'game_frame'), (2,'stereo'), (4,'shadow'),
                (8,'local_map'), (16,'preview'), (32,'legacy_scissor_enabled'))})
        rows.append(values)
    assert 1 <= len(rows) <= 48
    assert all(b['ordinal'] == a['ordinal']+1 for a,b in zip(rows, rows[1:]))
    assert any(row['world_draws'] > 0 for row in rows)
    result = dict(work_package='WP-1378-CLEAR-OBSERVATION', closed_and_audited=True,
        trace=str(path), trace_sha256=hashlib.sha256(data).hexdigest(),
        review=str(args.review), review_sha256=hashlib.sha256(args.review.read_bytes()).hexdigest(),
        tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        records=len(rows), rows=rows, cpu_enqueued_state_only=True,
        actual_gpu_execution_verified=False, physical_ps3_evidence=False,
        hardware_freeze_resolved=False)
    args.output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps(dict(records=len(rows), first_frame=rows[0]['frame'], last_frame=rows[-1]['frame'],
        unsuppressed_color_clears=[row for row in rows if row['derived']['color_requested'] and not row['suppressed']]), indent=2))


if __name__ == '__main__':
    main()
