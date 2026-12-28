#!/usr/bin/env python3
"""Prepare a bounded existing-OSG-statistics observer on the accepted WP1350 game."""
import argparse
import difflib
import json
from pathlib import Path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1350-uniform-names-nativepack-v1/candidate-identity.json'
BASELINE_SHA = 'b837ca7845250b6a29ee10ce3f6d7a9526ef64a253b47deb8e39110ea9411735'
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
NAME = 'apps/openmw/engine.cpp'
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/engine.cpp.obj'
SOURCE_SHA = 'ecf9c94b92f0576ce4f025aeeb97ef90ed69a16fb415392915b97325c03c6cca'
OBJECT_SHA = '91c6827c017dad6c36e0763b5cc55e89b67c5edad631611f8ea5084b15ec4b2c'
HEADERS = ('platform/ps3/renderer/ViewerTraversalStats.hpp',)
OSG = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg/source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db')


def transform(before):
    steps = [
        ('#include <platform/ps3/renderer/EngineFrameTiming.hpp>\n',
         '#include <platform/ps3/renderer/EngineFrameTiming.hpp>\n#include <platform/ps3/renderer/ViewerTraversalStats.hpp>\n'),
        ('    OpenMWPS3::Renderer::EngineFrameTiming ps3FrameTiming;\n',
         '    OpenMWPS3::Renderer::EngineFrameTiming ps3FrameTiming;\n    OpenMWPS3::Renderer::ViewerTraversalStats ps3ViewerStats;\n'),
        ('    OPENMW_PS3_FRAME_PHASE(Rendering);\n',
         '''#if defined(__PSL1GHT__)
    ps3ViewerStats.begin(*mViewer, frameNumber, ps3FrameTiming.enabled);
#endif
    OPENMW_PS3_FRAME_PHASE(Rendering);
'''),
        ('    OPENMW_PS3_FRAME_PHASE(LuaFinish);\n',
         '''    OPENMW_PS3_FRAME_PHASE(LuaFinish);
#if defined(__PSL1GHT__)
    ps3ViewerStats.finish(mViewer->getFrameStamp()->getFrameNumber());
#endif
'''),
        ('    ps3FrameTiming.finish(frameNumber, mViewer->getFrameStamp()->getFrameNumber(), frametime);\n',
         '''    ps3FrameTiming.finish(frameNumber, mViewer->getFrameStamp()->getFrameNumber(), frametime);
    if (OpenMWPS3::Renderer::EngineFrameTiming::lastFrameReported
        && OpenMWPS3::Renderer::EngineFrameTiming::lastReportedFrame == frameNumber)
        ps3ViewerStats.report(OpenMWPS3::Renderer::EngineFrameTiming::samples,
            frameNumber, mViewer->getFrameStamp()->getFrameNumber());
''')]
    after = before
    for old, new in steps:
        assert after.count(old) == 1
        after = after.replace(old, new, 1)
    reverse = after
    for old, new in reversed(steps):
        assert reverse.count(new) == 1
        reverse = reverse.replace(new, old, 1)
    assert reverse == before
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1351-ps3-viewer-traversal-stats.patch'
    assert not output.exists() and not args.manifest.exists() and not patch.exists()
    assert digest(BASELINE) == BASELINE_SHA and digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA
    baseline = json.loads(BASELINE.read_bytes())
    row = baseline['engine_applied_copies'][str(SOURCE / NAME)]
    before_path = Path(row['path'])
    assert digest(before_path) == row['sha256'] == '6c81214ecc09c09e1c850b4c3754269891d48f3621a87f2925ff1184bbf58a63'
    before = before_path.read_text(); candidate = transform(before)
    host = args.host_root.resolve(strict=True)
    assert 'WP1351_VIEWER_STATS_HOST_PASS' in (host / 'viewer-stats.log').read_text()
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'viewer-stats.o')}
    for p in (before_path, OSG / 'src/osgViewer/Renderer.cpp', OSG / 'src/osgViewer/ViewerBase.cpp', OSG / 'src/osg/Stats.cpp',
              OSG.parent.parent / 'build-host/lib/libosg.a', OSG.parent.parent / 'build-host/lib/libOpenThreads.a'):
        support[str(p)] = digest(p)
    for branch, text in [('before', before), ('candidate', candidate)]:
        path = output / branch / NAME; path.parent.mkdir(parents=True); path.write_bytes(text.encode())
    for name in HEADERS:
        path = output / 'candidate' / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1351', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={name: digest(ROOT / name) for name in HEADERS},
        engine_before_sha256={NAME: row['sha256']}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        targets={NAME: TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()}, host_support_sha256=support,
        diagnostic_only=True, production_candidate=False, source_reconstruction_passed=True,
        existing_osg_rendering_stats=True, gpu_queries_enabled=False, scene_statistics_enabled=False,
        camera_capacity=8, single_threaded_partition_required=True, collection_flags_restored=True,
        current_frame_required=True, uses_existing_engine_sample_limit=256, production_baseline_promoted=False)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1351_SOURCE_PREPARED diagnostic_only=1 cameras_max=8 live_osg_stats=1')


if __name__ == '__main__': main()
