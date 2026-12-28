#!/usr/bin/env python3
"""Seal reviewed host window images separately from native framebuffer acceptance."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = args.evidence.resolve(strict=True)
    review = json.loads(args.review.read_bytes())
    assert review['closed_and_audited'] and review['evidence_integrity_verified']
    assert Path(review['evidence']) == evidence
    assert not review['native_capture_requested'] and not review['native_framebuffer_accepted']
    for name, expected in review['checked_files_sha256'].items():
        assert digest(Path(name)) == expected, name
    identity_path = evidence / 'host-runtime-pid.json'
    identity = json.loads(identity_path.read_bytes())
    images = []
    for path in sorted(evidence.glob('window-*.json')):
        if path.stem == 'window-0001':
            continue  # Rejected Pillow capture included occluding desktop content.
        row = json.loads(path.read_bytes())
        assert row['source'] == 'Direct Win32 PrintWindow PW_RENDERFULLCONTENT, no desktop fallback'
        assert row['pid'] == identity['pid'] and row['host_identity_sha256'] == digest(identity_path)
        assert not row['guest_log_read'] and not row['guest_memory_read']
        assert not row['native_framebuffer_proof']
        png = Path(row['png'])
        assert png.parent == evidence and digest(png) == row['png_sha256']
        images.append(dict(path=str(png), sha256=row['png_sha256'],
                           receipt_path=str(path), receipt_sha256=digest(path)))
    assert len(images) == 31
    result = dict(work_package='WP-1370', review_sha256=digest(args.review),
        closed_and_audited=True, host_navigation_images=images,
        inspected_checkpoints={
            'window-0007.png': 'Ordinary Name pane displays 11111 after external Start accepted keyboard.',
            'window-0010.png': 'Movement tutorial dismissed; guard departs starting cabin.',
            'window-0013.png': 'Player entered lower corridor; guard and staircase ahead.',
            'window-0021.png': 'First stair approach turned too early and returned to lower corridor.',
            'window-0029.png': 'Second stair approach reached upper landing and doorway.',
            'window-0030.png': 'Upper ship room entered; guard and exit ladder ahead.',
            'window-0032.png': 'Exit ladder visible left of crosshair; no exit activation yet.'},
        rejected_capture='window-0001.png: occluding desktop content; excluded',
        last_capture_attempt='window-0033 failed because bounded runner had already stopped owned RPCS3',
        ordinary_controller_navigation_observed=True, ship_exit_verified=False,
        native_framebuffer_accepted=False, full_chargen_complete=False,
        hardware_new_game_accepted=False, hardware_frame_packed_accepted=False,
        physical_ps3_evidence=False, production_baseline_promoted=False)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print('WP1370_HOST_NAVIGATION_REVIEW images=31 native_capture=0 ship_exit=0 hardware_acceptance=0')


if __name__ == '__main__':
    main()
