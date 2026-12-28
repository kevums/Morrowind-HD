#!/usr/bin/env python3
"""Snapshot an isolated global-map RGBA copy candidate without editing engine inputs."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from verify_restoration_manifest_wp1316 import digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
NAME = 'apps/openmw/mwrender/globalmap.cpp'
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'
SOURCE_SHA = '11556c0089f2b3983de6c0d021461ef89143800fc30b4c5b1b770c45171d7732'
OBJECT_SHA = '35371d65dda8b671ed79f52b762a6a05b2066d7e236047f4a52af961b6e88237'
HEADER = 'platform/ps3/osg/OsgRgbaImageCopy.hpp'

INCLUDES = '''
#if defined(__PSL1GHT__)
#include <platform/ps3/osg/OsgRgbaImageCopy.hpp>
#include <platform/ps3/renderer/NearbyRenderDiagnostic.hpp>
#include <osg/Timer>
#include <cstdio>
#endif
'''
REPLACEMENT = '''#if defined(__PSL1GHT__)
            static std::atomic<std::uint32_t> copyRecords { 0 };
            auto& diagnostic = OpenMWPS3::Renderer::nearbyRenderDiagnostic;
            const auto ordinal = diagnostic.enabled.load() && diagnostic.mainTerrainFrames.load() < 16
                ? OpenMWPS3::Renderer::NearbyRenderDiagnostic::reserve(copyRecords, 8) : 0;
            const auto started = ordinal != 0 ? osg::Timer::instance()->tick() : osg::Timer_t {};
            const bool direct = imageDest.mImage && OpenMWPS3::OSG::copyRgbaImageRectangle(
                *mOverlayImage, imageDest.mX, imageDest.mY, *imageDest.mImage);
            if (!direct)
#endif
                mOverlayImage->copySubImage(imageDest.mX, imageDest.mY, 0, imageDest.mImage);
#if defined(__PSL1GHT__)
            if (ordinal != 0)
            {
                const auto elapsed = static_cast<unsigned long long>(
                    osg::Timer::instance()->delta_u(started, osg::Timer::instance()->tick()));
                const auto* source = imageDest.mImage.get();
                std::printf("OPENMW_PS3_WP1342_GLOBAL_MAP_COPY schema=1 ordinal=%u frame=%u "
                    "terrain_frames=%u direct=%u offset_x=%d offset_y=%d "
                    "src_width=%d src_height=%d src_depth=%d src_format=%u src_type=%u src_packing=%u "
                    "src_row_length=%d src_stride=%u dst_width=%d dst_height=%d dst_depth=%d "
                    "dst_format=%u dst_type=%u dst_packing=%u dst_row_length=%d dst_stride=%u copy_us=%llu\\n",
                    ordinal, diagnostic.frame.load(), diagnostic.mainTerrainFrames.load(), direct ? 1U : 0U,
                    imageDest.mX, imageDest.mY, source ? source->s() : 0, source ? source->t() : 0,
                    source ? source->r() : 0, source ? source->getPixelFormat() : 0,
                    source ? source->getDataType() : 0, source ? source->getPacking() : 0,
                    source ? source->getRowLength() : 0, source ? source->getRowStepInBytes() : 0,
                    mOverlayImage->s(), mOverlayImage->t(), mOverlayImage->r(),
                    mOverlayImage->getPixelFormat(), mOverlayImage->getDataType(), mOverlayImage->getPacking(),
                    mOverlayImage->getRowLength(), mOverlayImage->getRowStepInBytes(), elapsed);
            }
#endif'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1342-ps3-global-map-rgba-copy.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    if digest(SOURCE / NAME) != SOURCE_SHA or digest(ENGINE / TARGET) != OBJECT_SHA:
        raise RuntimeError('Global map source or object changed')
    host = args.host_root.resolve(strict=True)
    if 'WP1342_RGBA_COPY_HOST_PASS layouts=384 ' not in (host / 'rgba-copy.log').read_text():
        raise RuntimeError('Missing real OSG equivalence/large-copy evidence')
    before = (SOURCE / NAME).read_text()
    include_anchor = '#include <osg/Texture2D>\n'
    call = '            mOverlayImage->copySubImage(imageDest.mX, imageDest.mY, 0, imageDest.mImage);'
    if before.count(include_anchor) != 1 or before.count(call) != 1: raise RuntimeError('Unexpected source shape')
    candidate = before.replace(include_anchor, include_anchor + INCLUDES, 1).replace(call, REPLACEMENT, 1)
    for branch, data in (('before', before), ('candidate', candidate)):
        path = output / branch / NAME
        path.parent.mkdir(parents=True)
        path.write_bytes(data.encode())
    header_copy = output / 'candidate' / HEADER
    header_copy.parent.mkdir(parents=True)
    header_copy.write_bytes((ROOT / HEADER).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    report = dict(work_package='WP-1342', engine_source=NAME, target=TARGET, original_object_sha256=OBJECT_SHA,
        engine_before_sha256=SOURCE_SHA, engine_candidate_sha256=digest(output / 'candidate' / NAME),
        source_sha256={HEADER: digest(ROOT / HEADER)}, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), patch=str(patch), patch_sha256=digest(patch),
        host_root=str(host), host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()},
        authoritative_engine_inputs_unchanged=digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA)
    args.manifest.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1342_SOURCE_PREPARED original_engine_unchanged=1', flush=True)


if __name__ == '__main__':
    main()
