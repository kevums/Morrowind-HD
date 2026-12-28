#!/usr/bin/env python3
"""Prepare bounded UI capacity changes from the measured WP1357 traversal."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ('platform/ps3/osg/OsgMyGuiBridge.hpp', 'platform/ps3/rsx/RsxNativeWorldBackend.hpp')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transform(name, text):
    changes = {
        HEADERS[0]: [('MaxGeometryResidents = 128;', 'MaxGeometryResidents = 640;'),
            ('// A live menu traversal currently emits close to one hundred distinct\n'
             '        // geometry arrays. Stereo defers those packets until both world eyes\n'
             '        // are complete, so keep the complete traversal resident until replay.',
             '// WP1357 observed 534 menu arrays evicted and uploaded every frame.\n'
             '        // Retain the complete traversal, with bounded headroom. Stereo\n'
             '        // replay also requires those geometry handles to remain resident.')],
        HEADERS[1]: [('MaxGeometryResources = 577;', 'MaxGeometryResources = 1089;'),
            ('ReservedUiGeometryResources = 129;', 'ReservedUiGeometryResources = 641;'),
            ('MaxDeferredStereoUiPackets = 256;', 'MaxDeferredStereoUiPackets = 1024;')],
    }[name]
    for old, new in changes:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-review', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    assert not out.exists()
    review = json.loads(args.runtime_review.read_bytes())
    assert review['work_package'] == 'WP-1357' and review['closed_and_audited']
    menu = review['scheduled_frame_windows']['scheduled_menu']['statistics']
    assert menu['capacity']['median'] == menu['geometry_uploads']['median'] == 534
    assert menu['geometry_hits']['median'] == menu['modified']['median'] == 0
    rows = {}
    for name in HEADERS:
        original = ROOT / name
        destination = out / 'candidate' / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(transform(name, original.read_text()), encoding='utf-8')
        rows[name] = dict(original=str(original), original_sha256=digest(original),
            candidate=str(destination), candidate_sha256=digest(destination))
    # Host probe compiles the actual bridge against the isolated header.
    for name in ('OsgMyGuiBridge.cpp', 'OsgUiObservation.hpp'):
        src = ROOT / 'artifacts/diagnostics/wp1357-ui-observation-source-v1/platform/ps3/osg' / name
        dst = out / 'candidate/platform/ps3/osg' / name
        dst.write_bytes(src.read_bytes())
    manifest = dict(work_package='WP-1359', runtime_review=str(args.runtime_review.resolve()),
        runtime_review_sha256=digest(args.runtime_review), files=rows,
        ui_geometry_slots=640, reserved_ui_geometry_slots=641, world_geometry_slots=448,
        stereo_ui_packets=1024, unchanged_geometry_budget_bytes=64*1024*1024,
        unchanged_texture_budget_bytes=64*1024*1024, production_baseline_promoted=False)
    (out / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('WP1359_SOURCE_PASS ui_slots=640 world_slots=448 stereo_packets=1024')


if __name__ == '__main__':
    main()
