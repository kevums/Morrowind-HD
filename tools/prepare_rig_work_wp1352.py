#!/usr/bin/env python3
"""Prepare bounded rig cull/skin and update-bounds observers on WP1351."""
import argparse
import difflib
import json
from pathlib import Path
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1351-viewer-stats-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '391e7a7083d923fb1a1478cbe0cd3f32f75abdefabfc9bcb4d77a86eccea822a'
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
HEADERS = ('platform/ps3/renderer/RigWorkTiming.hpp',)
TARGETS = {
    'apps/openmw/engine.cpp': 'apps/openmw/CMakeFiles/openmw-lib.dir/engine.cpp.obj',
    'components/sceneutil/riggeometry.cpp': 'components/CMakeFiles/components.dir/sceneutil/riggeometry.cpp.obj',
}
SOURCE_SHA = {
    'apps/openmw/engine.cpp': 'ecf9c94b92f0576ce4f025aeeb97ef90ed69a16fb415392915b97325c03c6cca',
    'components/sceneutil/riggeometry.cpp': '653c28120c837fca932e89bdadaa0354e7368486f7fdc322692c5284cbf77505',
}
OBJECT_SHA = {
    TARGETS['apps/openmw/engine.cpp']: '91c6827c017dad6c36e0763b5cc55e89b67c5edad631611f8ea5084b15ec4b2c',
    TARGETS['components/sceneutil/riggeometry.cpp']: '7b791114e2316d39e10f9b6351a05046317d899a032ca896e2453cd7bc73298e',
}


def guarded(lines):
    return '#if defined(__PSL1GHT__)\n' + lines + '#endif\n'


def transform(name, before):
    if name == 'apps/openmw/engine.cpp':
        steps = [('#include <platform/ps3/renderer/ViewerTraversalStats.hpp>\n',
            '#include <platform/ps3/renderer/ViewerTraversalStats.hpp>\n#include <platform/ps3/renderer/RigWorkTiming.hpp>\n')]
        for index, call in enumerate(('updateTraversal', 'renderingTraversals')):
            old = f'    mViewer->{call}();\n'
            steps.append((old, guarded('    {\n        OpenMWPS3::Renderer::RigWorkTiming::Window ps3RigWindow('
                f'{index}, frameNumber, mViewer->getFrameStamp()->getFrameNumber(),\n'
                '            ps3FrameTiming.enabled && mViewer->getThreadingModel() == osgViewer::Viewer::SingleThreaded);\n')
                + old + guarded('    }\n')))
        old = '            frameNumber, mViewer->getFrameStamp()->getFrameNumber());\n'
        steps.append((old, old + '    if (OpenMWPS3::Renderer::EngineFrameTiming::lastFrameReported\n'
            '        && OpenMWPS3::Renderer::EngineFrameTiming::lastReportedFrame == frameNumber)\n'
            '        OpenMWPS3::Renderer::RigWorkTiming::report(OpenMWPS3::Renderer::EngineFrameTiming::samples,\n'
            '            frameNumber, mViewer->getFrameStamp()->getFrameNumber(),\n'
            '            mViewer->getThreadingModel() == osgViewer::Viewer::SingleThreaded);\n'))
    else:
        assert name == 'components/sceneutil/riggeometry.cpp'
        steps = [('#include "riggeometry.hpp"\n', '#include "riggeometry.hpp"\n\n' + guarded(
            '#include <platform/ps3/renderer/RigWorkTiming.hpp>\n'))]
        old = '    void RigGeometry::cull(osg::NodeVisitor* nv)\n    {\n'
        steps.append((old, old + guarded('        using RigTiming = OpenMWPS3::Renderer::RigWorkTiming;\n'
            '        RigTiming::Scope ps3RigWork(nv->getTraversalNumber());\n')))
        old = '            osg::Geometry& geom = *getGeometry(mLastFrameNumber);\n'
        steps.append((old, guarded('            ps3RigWork.outcome(true);\n'
            '            ps3RigWork.mark(RigTiming::Apply);\n') + old))
        old = '            nv->popFromNodePath();\n            return;\n'
        steps.append((old, '            nv->popFromNodePath();\n' + guarded(
            '            ps3RigWork.mark(RigTiming::Cleanup);\n') + '            return;\n'))
        old = '        mSkeleton->updateBoneMatrices(traversalNumber);\n'
        steps.append((old, guarded('        ps3RigWork.outcome(false, mNodes.size());\n'
            '        ps3RigWork.mark(RigTiming::Bones);\n') + old + guarded(
            '        ps3RigWork.mark(RigTiming::Matrices);\n')))
        old = '        for (const auto& [influences, vertices] : mData->mInfluences)\n        {\n'
        steps.append((old, guarded('        ps3RigWork.mark(RigTiming::Skin);\n') + old + guarded(
            '            ps3RigWork.group(vertices.size(), normalDst != nullptr, tangentDst != nullptr);\n')))
        old = '        positionDst->dirty();\n'
        steps.append((old, guarded('        ps3RigWork.mark(RigTiming::Dirty);\n') + old))
        old = '        nv->pushOntoNodePath(&geom);\n'
        steps.append((old, guarded('        ps3RigWork.mark(RigTiming::Apply);\n') + old))
        old = '        nv->popFromNodePath();\n    }\n'
        steps.append((old, '        nv->popFromNodePath();\n' + guarded(
            '        ps3RigWork.mark(RigTiming::Cleanup);\n') + '    }\n'))
        old = '    void RigGeometry::updateBounds(osg::NodeVisitor* nv)\n    {\n'
        steps.append((old, old + guarded('        OpenMWPS3::Renderer::RigWorkTiming::Scope ps3RigBounds('
            'nv->getTraversalNumber(), true);\n')))
    after = before
    for old, new in steps:
        # Match complete lines: the eight-space apply anchor must not match the
        # twelve-space cached path that already has its own phase boundary.
        import re
        pattern = re.compile('^' + re.escape(old), re.MULTILINE)
        assert len(pattern.findall(after)) == 1, old
        after = pattern.sub(lambda _: new, after, count=1)
    reverse = after
    for old, new in reversed(steps):
        assert reverse.count(new) == 1, new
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
    patch = ROOT / 'overlays/openmw-0.51.0/wp1352-ps3-rig-work-timing.patch'
    assert not output.exists() and not args.manifest.exists() and not patch.exists()
    assert digest(BASELINE) == BASELINE_SHA
    baseline = json.loads(BASELINE.read_bytes())
    host = args.host_root.resolve(strict=True)
    assert 'WP1352_RIG_WORK_HOST_PASS' in (host / 'rig-work.log').read_text()
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'rig-work.o')}
    before_hashes, candidate_hashes, patches = {}, {}, []
    for name, target in TARGETS.items():
        assert digest(SOURCE / name) == SOURCE_SHA[name] and digest(ENGINE / target) == OBJECT_SHA[target]
        row = baseline['engine_applied_copies'].get(str(SOURCE / name), dict(path=str(SOURCE / name), sha256=SOURCE_SHA[name]))
        before_path = Path(row['path']); assert digest(before_path) == row['sha256']
        before = before_path.read_text(); after = transform(name, before)
        support[str(before_path)] = row['sha256']
        for branch, value in [('before', before), ('candidate', after)]:
            path = output / branch / name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value.encode())
        before_hashes[name] = row['sha256']; candidate_hashes[name] = digest(output / 'candidate' / name)
        patches.extend(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
            fromfile='a/' + name, tofile='b/' + name))
    for name in HEADERS:
        path = output / 'candidate' / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    patch.write_bytes(''.join(patches).encode())
    report = dict(work_package='WP-1352', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={name: digest(ROOT / name) for name in HEADERS},
        engine_before_sha256=before_hashes, engine_candidate_sha256=candidate_hashes, targets=TARGETS,
        patch=str(patch), patch_sha256=digest(patch), host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()},
        host_support_sha256=support, diagnostic_only=True, production_candidate=False, production_baseline_promoted=False,
        production_baseline='WP-1350', source_reconstruction_passed=True, single_threaded_required=True,
        windows=['update', 'render'], per_vertex_clocks=False, uses_existing_engine_sample_limit=256)
    args.manifest.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1352_SOURCE_PREPARED diagnostic_only=1 units=2 windows=2')


if __name__ == '__main__': main()
