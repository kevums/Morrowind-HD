#!/usr/bin/env python3
"""Prepare conservative UI clipping before any native resource upload or draw."""
import argparse
import json
from pathlib import Path

from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'artifacts/diagnostics/wp1357-ui-observation-source-v1/platform/ps3/osg/OsgMyGuiBridge.cpp'
CAPACITY = ROOT / 'artifacts/diagnostics/wp1359-ui-capacity-source-v1/candidate/platform/ps3/osg/OsgMyGuiBridge.hpp'


def transform(text):
    old = '#include "OsgMyGuiBridge.hpp"\n'
    assert text.count(old) == 1
    text = text.replace(old, old + '#include "OsgUiClip.hpp"\n')
    old = '''        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        if (!ensureGeometry(vertices, vertexCount, array, geometry))'''
    new = '''        // MyGUI keeps inactive controller panes outside the viewport.
        // Avoid uploading and submitting batches that the GPU would clip.
        if (uiBatchOutsideClip(std::span(vertices, vertexCount)))
            return true;

''' + old
    assert text.count(old) == 1
    return text.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    assert not out.exists()
    target = out / 'platform/ps3/osg/OsgMyGuiBridge.cpp'
    target.parent.mkdir(parents=True)
    target.write_text(transform(SOURCE.read_text()))
    header = ROOT / 'platform/ps3/osg/OsgUiClip.hpp'
    for source in (CAPACITY, SOURCE.with_name('OsgUiObservation.hpp'), header):
        target.with_name(source.name).write_bytes(source.read_bytes())
    report = dict(work_package='WP-1361', original_source=str(SOURCE), original_sha256=digest(SOURCE),
        candidate_source=str(target), candidate_sha256=digest(target),
        capacity_header=str(CAPACITY), capacity_header_sha256=digest(CAPACITY),
        clip_header=str(header), clip_header_sha256=digest(header),
        native_built=False, runtime_tested=False, production_baseline_promoted=False)
    (out / 'source-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    print('WP1361_SOURCE_PASS conservative_clip=1 native_built=0')


if __name__ == '__main__':
    main()
