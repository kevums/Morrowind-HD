#!/usr/bin/env python3
"""Prepare an isolated collision-pool capacity change on WP1342."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASELINE = ROOT / 'artifacts/diagnostics/wp1342-rgba-copy-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '25354b49e87fc550e476732d83a886967d6f82d5634f74bd647edede5a63fb84'
NAME = 'apps/openmw/mwphysics/physicssystem.cpp'
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwphysics/physicssystem.cpp.obj'
SOURCE_SHA = '16bf671c9b2391720ecdf43fdafe080299dfe8e1810ceac53eb8a4dffdb4959f'
OBJECT_SHA = '2e4daefd7b36246fb6b34331869f0def27cbe069989c48cd54d36876fb2764f6'
HEADER = 'platform/ps3/physics/CollisionPoolPolicy.hpp'
INCLUDES = '''
#if defined(__PSL1GHT__)
#include <platform/ps3/physics/CollisionPoolPolicy.hpp>
#include <LinearMath/btPoolAllocator.h>
#include <cstdint>
#endif
'''
OLD = '        mCollisionConfiguration = std::make_unique<btDefaultCollisionConfiguration>();'
NEW = '''#if defined(__PSL1GHT__)
        mCollisionConfiguration = std::make_unique<btDefaultCollisionConfiguration>(
            OpenMWPS3::Physics::collisionPoolConfiguration());
#else
''' + OLD + '''
#endif'''
REPORT = '''
#if defined(__PSL1GHT__)
        // One startup record describes preallocation, not a collision cap.
        const auto* manifoldPool = mCollisionConfiguration->getPersistentManifoldPool();
        const auto* algorithmPool = mCollisionConfiguration->getCollisionAlgorithmPool();
        const btDefaultCollisionConstructionInfo defaultInfo;
        const std::uint64_t poolBytes = std::uint64_t(manifoldPool->getElementSize()) * manifoldPool->getMaxCount()
            + std::uint64_t(algorithmPool->getElementSize()) * algorithmPool->getMaxCount();
        const std::uint64_t defaultBytes = std::uint64_t(manifoldPool->getElementSize())
                * defaultInfo.m_defaultMaxPersistentManifoldPoolSize
            + std::uint64_t(algorithmPool->getElementSize()) * defaultInfo.m_defaultMaxCollisionAlgorithmPoolSize;
        std::printf("OPENMW_PS3_WP1346_COLLISION_POOLS schema=1 manifold_entries=%d algorithm_entries=%d "
            "manifold_element=%d algorithm_element=%d pool_bytes=%llu default_manifold_entries=%d "
            "default_algorithm_entries=%d avoided_preallocation_bytes=%llu dynamic_contacts=%d dispatcher_flags=%d\\n",
            manifoldPool->getMaxCount(), algorithmPool->getMaxCount(), manifoldPool->getElementSize(),
            algorithmPool->getElementSize(), static_cast<unsigned long long>(poolBytes),
            defaultInfo.m_defaultMaxPersistentManifoldPoolSize, defaultInfo.m_defaultMaxCollisionAlgorithmPoolSize,
            static_cast<unsigned long long>(defaultBytes - poolBytes),
            (mDispatcher->getDispatcherFlags() & btCollisionDispatcher::CD_DISABLE_CONTACTPOOL_DYNAMIC_ALLOCATION) == 0 ? 1 : 0,
            mDispatcher->getDispatcherFlags());
#endif
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1346-ps3-collision-pools.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    assert digest(BASELINE) == BASELINE_SHA and digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA
    host = args.host_root.resolve(strict=True)
    assert 'WP1346_COLLISION_POOLS_HOST_PASS saved_bytes=6307840 contacts=2560 queries=68 overflow=1 release=1 recontact=1 leaks=0' in (host / 'collision-pools.log').read_text()
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'collision-pools.o')}
    bullet = Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
    for relative in ('build-host/src/BulletCollision/libBulletCollision.a',
                     'build-host/src/LinearMath/libLinearMath.a', 'build-host/build.ninja',
                     'source/bullet3-3.17/src/BulletCollision/CollisionDispatch/btDefaultCollisionConfiguration.cpp',
                     'source/bullet3-3.17/src/BulletCollision/CollisionDispatch/btCollisionDispatcher.cpp'):
        support[str(bullet / relative)] = digest(bullet / relative)
    before = (SOURCE / NAME).read_text()
    include = '#include "physicssystem.hpp"\n'
    dispatcher = '        mDispatcher = std::make_unique<btCollisionDispatcher>(mCollisionConfiguration.get());\n'
    assert before.count(include) == before.count(OLD) == before.count(dispatcher) == 1
    candidate = before.replace(include, include + INCLUDES, 1).replace(OLD, NEW, 1).replace(dispatcher, dispatcher + REPORT, 1)
    assert candidate.replace(INCLUDES, '', 1).replace(NEW, OLD, 1).replace(REPORT, '', 1) == before
    for branch, text in [('before', before), ('candidate', candidate)]:
        path = output / branch / NAME; path.parent.mkdir(parents=True); path.write_bytes(text.encode())
    path = output / 'candidate' / HEADER; path.parent.mkdir(parents=True); path.write_bytes((ROOT / HEADER).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True), fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1346', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={HEADER: digest(ROOT / HEADER)},
        engine_before_sha256={NAME: digest(output / 'before' / NAME)}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        targets={NAME: TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()},
        host_support_sha256=support,
        preallocated_entries=512, dynamic_overflow_unchanged=True, source_reconstruction_passed=True,
        production_promotion_requires_native_and_runtime=True)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1346_SOURCE_PREPARED baseline_wp1342=1 pools=512 dynamic_overflow_unchanged=1')


if __name__ == '__main__':
    main()
