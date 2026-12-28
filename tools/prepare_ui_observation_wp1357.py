#!/usr/bin/env python3
"""Prepare an isolated UI bridge observer; never change the production source."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'platform/ps3/osg/OsgMyGuiBridge.cpp'
SOURCE_SHA = 'ea128d1aed21f044742f7d91ad14f171c6f068f2b9b8fcab9ffce0272e9570bd'


def sha(data): return hashlib.sha256(data).hexdigest()


def transform(text):
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    replace('#include "OsgMyGuiBridge.hpp"\n', '#include "OsgMyGuiBridge.hpp"\n#include "OsgUiObservation.hpp"\n')
    replace('        ++mStats.batchesVisited;\n',
        '        UiObservation::begin(this, mStats, vertices, vertexCount, array, texture);\n        ++mStats.batchesVisited;\n')
    replace('                ++mStats.geometryInvalidations;\n                if (destination == nullptr)',
        '                ++mStats.geometryInvalidations;\n                UiObservation::invalidate(UiObservation::Invalidation::Expired);\n                if (destination == nullptr)')
    replace('                ++mStats.geometryInvalidations;\n                destination = &entry;',
        '                ++mStats.geometryInvalidations;\n                UiObservation::invalidate(UiObservation::Invalidation::Modified);\n                destination = &entry;')
    replace('            ++mStats.geometryInvalidations;\n        }',
        '            ++mStats.geometryInvalidations;\n            UiObservation::invalidate(UiObservation::Invalidation::Capacity);\n        }')
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    if out.exists(): parser.error('Output must be new')
    before = (ROOT / NAME).read_bytes()
    assert sha(before) == SOURCE_SHA
    after = transform(before.decode()).encode()
    destination = out / NAME
    destination.parent.mkdir(parents=True)
    destination.write_bytes(after)
    header = ROOT / 'platform/ps3/osg/OsgUiObservation.hpp'
    copy = destination.with_name(header.name)
    copy.write_bytes(header.read_bytes())
    manifest = dict(work_package='WP-1357', diagnostic_only=True,
        original_source=str(ROOT / NAME), original_sha256=SOURCE_SHA,
        candidate_source=str(destination), candidate_sha256=sha(after),
        observer_header=str(copy), observer_sha256=sha(copy.read_bytes()),
        source_unchanged=(ROOT / NAME).read_bytes() == before,
        native_built=False, runtime_observed=False, production_baseline_promoted=False)
    (out / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__': main()
