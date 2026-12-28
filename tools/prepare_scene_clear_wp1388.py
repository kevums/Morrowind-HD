"""Reclaim departed scene caches on full state cleanup, retaining WP1386 gameplay."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1386-tutorial-prompts-nativepack-v1/candidate-identity.json'
BASE_SHA = '34bb638a1485664f278d24fc49611d4ceed866a587db16c39c433eb190633b1d'
RELATIVE = 'apps/openmw/mwworld/scene.cpp'
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


REPORTER = '''    void reportPs3SceneClearMemory(const char* stage)
    {
        Ps3SceneInsertMemoryInfo memory {};
        const s32 result = queryPs3SceneInsertMemory(&memory);
        const struct mallinfo heap = mallinfo();
        std::printf(
            "OPENMW_PS3_WP1388_SCENE_CLEAR_MEMORY schema=1 stage=%s "
            "query_result=%d kernel_total=%u kernel_free=%u arena=%d "
            "allocated=%d free=%d releasable=%d mmap_bytes=%d mmap_regions=%d\\n",
            stage, static_cast<int>(result), memory.total, memory.available,
            heap.arena, heap.uordblks, heap.fordblks, heap.keepcost,
            heap.hblkhd, heap.hblks);
        std::fflush(stdout);
    }

'''
RECLAIM = '''        // Full state cleanup has unloaded every cell. Match the existing
        // interior-transition reclamation before another world is loaded.
        // Kernel free pages exclude reusable libc blocks: report both without
        // changing the activation reserve or treating fragmented free as contiguous.
        reportPs3SceneClearMemory("cells_unloaded");
        const auto nativeResources = OpenMWPS3::OSG::clearNativeWorldResourceCache();
        reportPs3SceneClearMemory("native_cache_cleared");
        const std::size_t viewEntries = mRendering.clearTerrainViewCache();
        reportPs3SceneClearMemory("terrain_views_cleared");
        const std::size_t unrefs = mRendering.flushUnrefQueueAndWait();
        reportPs3SceneClearMemory("unrefs_drained");
        mRendering.getResourceSystem()->clearCache();
        reportPs3SceneClearMemory("resource_caches_cleared");
        const int trimResult = malloc_trim(0);
        reportPs3SceneClearMemory("allocator_trimmed");
        std::printf(
            "OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM schema=1 native_sink=%u "
            "geometry_residents=%u texture_residents=%u geometry_native_bytes=%llu "
            "texture_native_bytes=%llu readback_bytes=%llu readback_released=%u "
            "view_entries=%llu unrefs_flushed=%llu allocator_trim_result=%d\\n",
            nativeResources.sinkPresent ? 1U : 0U, nativeResources.geometryResidents,
            nativeResources.textureResidents,
            static_cast<unsigned long long>(nativeResources.geometryNativeBytes),
            static_cast<unsigned long long>(nativeResources.textureNativeBytes),
            static_cast<unsigned long long>(nativeResources.transientReadbackBytes),
            nativeResources.transientReadbackReleased ? 1U : 0U,
            static_cast<unsigned long long>(viewEntries),
            static_cast<unsigned long long>(unrefs), trimResult);
        std::fflush(stdout);
'''


def transform(text):
    anchor = '    constexpr std::uint32_t ps3DoorPreloadReserveBytes = '
    assert text.count(anchor) == 1
    text = text.replace(anchor, REPORTER+anchor)
    begin = '    void Scene::clear()\n    {\n'
    assert text.count(begin) == 1
    text = text.replace(begin, begin+'#if defined(__PSL1GHT__)\n        reportPs3SceneClearMemory("begin");\n#endif\n')
    end = '        mPreloader->clear();\n#if defined(__PSL1GHT__)\n        mPs3ChargenWorldSuspended = false;'
    assert text.count(end) == 1
    return text.replace(end, end.replace('        mPs3ChargenWorldSuspended', RECLAIM+'        mPs3ChargenWorldSuspended'))


def clear_body(text):
    start = text.index('    void Scene::clear()')
    end = text.index('    osg::Vec4i Scene::gridCenterToBounds', start)
    return text[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    assert len(base['units']) == 44
    row = base['engine_applied_copies'][str(SOURCE/RELATIVE)]
    original = Path(row['path'])
    assert digest(original) == row['sha256']
    output = args.output.resolve()
    assert not output.exists()
    before = original.read_text()
    after = transform(before)
    for role, text in (('control', before), ('candidate', after)):
        path = output/role/RELATIVE
        path.parent.mkdir(parents=True)
        path.write_bytes(text.encode())
    patch = ROOT/'overlays/openmw-0.51.0/wp1388-ps3-scene-clear-reclaim.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+RELATIVE, tofile='b/'+RELATIVE)).encode())
    result = dict(work_package='WP-1388', baseline=str(BASE), baseline_sha256=BASE_SHA,
        relative=RELATIVE, original=str(original), original_sha256=digest(original),
        patch=str(patch), patch_sha256=digest(patch),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        native_built=False, runtime_tested=False, hardware_freeze_resolved=False)
    for role in ('control', 'candidate'):
        path = output/role/RELATIVE
        result[role] = str(path)
        result[role+'_sha256'] = digest(path)
    (output/'source-manifest.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1388_SCENE_CLEAR_SOURCE_PREPARED activation_policy_unchanged=1')


if __name__ == '__main__':
    main()
