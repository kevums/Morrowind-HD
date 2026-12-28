#!/usr/bin/env python3
"""Snapshot a two-point image/cache census on the accepted WP1342 source."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from verify_restoration_manifest_wp1316 import digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASELINE = ROOT / 'artifacts/diagnostics/wp1342-rgba-copy-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '25354b49e87fc550e476732d83a886967d6f82d5634f74bd647edede5a63fb84'
IMAGE = 'components/resource/imagemanager.cpp'
IMAGE_TARGET = 'components/CMakeFiles/components.dir/resource/imagemanager.cpp.obj'
IMAGE_SHA = '734238cf32500897ab0c2e7b7b1ba4edfe58540031e4e761bf3a7b66ed285afa'
IMAGE_OBJ_SHA = '0d7f353a257861403355baf5f1efe36b26e50fbceca3e90a2eaf42c762ba6780'
SCENE = 'apps/openmw/mwworld/scene.cpp'
SCENE_TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj'
SCENE_SHA = '56eca6d8f0ff2b9460145c29685eecfd4f3db8f2805563ef2cc8861f21f26207'
HEADER = 'platform/ps3/osg/CpuImageMemoryCensus.hpp'

IMAGE_INCLUDES = '''
#if defined(__PSL1GHT__)
#include <platform/ps3/osg/CpuImageMemoryCensus.hpp>
#include <osg/Stats>
#include <cstdio>
#endif
'''
IMAGE_REPORT = '''#if defined(__PSL1GHT__)
        if (stats->collectStats("ps3 image memory"))
        {
            OpenMWPS3::OSG::CpuImageMemoryCensus<> census;
            mCache->call([&](const auto& name, osg::Object* object) {
                census.add(name.c_str(), dynamic_cast<osg::Image*>(object));
            });
            std::printf("OPENMW_PS3_WP1344_CPU_IMAGES schema=1 sample=%u entries=%llu "
                "non_images=%llu unique_images=%llu duplicate_images=%llu empty_images=%llu "
                "one_ref_images=%llu multi_ref_images=%llu logical_bytes=%llu union_bytes=%llu "
                "union_spans=%llu overlapping_images=%llu truncated=%llu invalid_spans=%llu "
                "complete=%u allocator_bytes_claimed=0\\n", frameNumber,
                static_cast<unsigned long long>(census.entries), static_cast<unsigned long long>(census.nonImages),
                static_cast<unsigned long long>(census.imageCount), static_cast<unsigned long long>(census.duplicateImages),
                static_cast<unsigned long long>(census.emptyImages), static_cast<unsigned long long>(census.oneReferenceImages),
                static_cast<unsigned long long>(census.multipleReferenceImages), static_cast<unsigned long long>(census.logicalBytes),
                static_cast<unsigned long long>(census.uniqueSpanBytes), static_cast<unsigned long long>(census.spanCount),
                static_cast<unsigned long long>(census.overlappingImages), static_cast<unsigned long long>(census.truncatedImages),
                static_cast<unsigned long long>(census.invalidSpans), census.complete() ? 1U : 0U);
            unsigned int rank = 0;
            for (const auto& value : census.largest)
            {
                if (value.bytes == 0) break;
                std::printf("OPENMW_PS3_WP1344_CPU_IMAGE_LARGEST schema=1 sample=%u rank=%u bytes=%llu "
                    "width=%d height=%d depth=%d references=%d format=%u type=%u mipmaps=%u name=%s\\n",
                    frameNumber, ++rank, static_cast<unsigned long long>(value.bytes), value.width, value.height,
                    value.depth, value.references, value.format, value.type, value.mipmaps, value.name.data());
            }
        }
#endif
'''
SCENE_INCLUDES = '''#include <platform/ps3/renderer/NearbyRenderDiagnostic.hpp>
#include <osg/Stats>
'''
SCENE_REPORT = '''
            // Observe the first activation batch and first memory block, without
            // expiring, releasing, reloading or resizing any image resource.
            static unsigned int cpuImageCensusSamples = 0;
            if (OpenMWPS3::Renderer::nearbyRenderDiagnostic.enabled.load()
                && cpuImageCensusSamples < 2 && (cpuImageCensusSamples == 0 || memoryBlocked))
            {
                const unsigned int censusSample = ++cpuImageCensusSamples;
                const struct mallinfo observerBefore = mallinfo();
                {
                    osg::ref_ptr<osg::Stats> stats = new osg::Stats("WP1344", 1);
                    stats->collectStats("ps3 image memory", true);
                    mRendering.getResourceSystem()->reportStats(censusSample, stats);
                    const auto& metrics = stats->getAttributeMap(censusSample);
                    unsigned int emitted = 0;
                    for (const auto& [name, value] : metrics)
                    {
                        if (emitted++ == 64) break;
                        std::printf("OPENMW_PS3_WP1344_CACHE_METRIC schema=1 sample=%u value=%.0f name=%s\\n",
                            censusSample, value, name.c_str());
                    }
                    std::printf("OPENMW_PS3_WP1344_CACHE_METRICS schema=1 sample=%u count=%llu complete=%u\\n",
                        censusSample, static_cast<unsigned long long>(metrics.size()), metrics.size() <= 64 ? 1U : 0U);
                }
                const struct mallinfo observerAfter = mallinfo();
                std::printf("OPENMW_PS3_WP1344_IMAGE_CENSUS_BOUNDARY schema=1 sample=%u residents=%u blocked=%u "
                    "kernel_free=%u arena_before=%d allocated_before=%d arena_after=%d allocated_after=%d "
                    "observer_allocated_delta=%d policy_changed=0\\n", censusSample, residents, memoryBlocked ? 1U : 0U,
                    memoryAfter.available, observerBefore.arena, observerBefore.uordblks,
                    observerAfter.arena, observerAfter.uordblks, observerAfter.uordblks - observerBefore.uordblks);
            }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1344-ps3-cpu-image-census.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    if digest(BASELINE) != BASELINE_SHA or digest(SOURCE / IMAGE) != IMAGE_SHA or digest(ENGINE / IMAGE_TARGET) != IMAGE_OBJ_SHA:
        raise RuntimeError('Native baseline changed')
    host = args.host_root.resolve(strict=True)
    if 'WP1344_CPU_IMAGE_HOST_PASS' not in (host / 'cpu-image.log').read_text(): raise RuntimeError('Host census checks missing')
    image_before = (SOURCE / IMAGE).read_text()
    scene_path = ROOT / 'artifacts/diagnostics/wp1330-engine-source-v1/production' / SCENE
    if digest(scene_path) != SCENE_SHA: raise RuntimeError('Production scene changed')
    scene_before = scene_path.read_text()
    marker = '        Resource::reportStats("Image", frameNumber, mCache->getStats(), *stats);'
    scene_marker = '            std::printf(\n                "OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE schema=1'
    assert image_before.count(marker) == 1 and scene_before.count(scene_marker) == 1
    assert image_before.count('#include "imagemanager.hpp"\n') == 1
    assert scene_before.count('#include <platform/ps3/osg/OsgNativeWorldBridge.hpp>\n') == 1
    texts = {
        IMAGE: (image_before, image_before.replace('#include "imagemanager.hpp"\n', '#include "imagemanager.hpp"\n' + IMAGE_INCLUDES, 1).replace(marker, IMAGE_REPORT + marker, 1)),
        SCENE: (scene_before, scene_before.replace('#include <platform/ps3/osg/OsgNativeWorldBridge.hpp>\n', '#include <platform/ps3/osg/OsgNativeWorldBridge.hpp>\n' + SCENE_INCLUDES, 1).replace(scene_marker, SCENE_REPORT + scene_marker, 1)),
    }
    diffs = []
    for name, (before, candidate) in texts.items():
        for branch, text in [('before', before), ('candidate', candidate)]:
            p = output / branch / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text.encode())
        diffs.extend(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True), fromfile='a/' + name, tofile='b/' + name))
    patch.write_bytes(''.join(diffs).encode())
    hcopy = output / 'candidate' / HEADER; hcopy.parent.mkdir(parents=True); hcopy.write_bytes((ROOT / HEADER).read_bytes())
    manifest = dict(work_package='WP-1344', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={HEADER: digest(ROOT / HEADER)},
        engine_before_sha256={name: digest(output / 'before' / name) for name in texts},
        engine_candidate_sha256={name: digest(output / 'candidate' / name) for name in texts},
        targets={IMAGE: IMAGE_TARGET, SCENE: SCENE_TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()}, diagnostic_only=True)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1344_SOURCE_PREPARED production_scene_retained=1 baseline_wp1342=1')


if __name__ == '__main__':
    main()
