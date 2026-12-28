"""Prepare isolated revisit streaming sources without touching the parked engine."""
import difflib
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT = ART / 'wp1443-revisit-source-v2'


def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1442-working-set-source-v1', OUT)
    base = json.loads((ART / 'wp1436-exterior-heap-nativepack-v1/candidate-identity.json').read_text())
    overrides = base['engine_applied_copies'] | base['retained_root_controls']
    originals = {}

    def read(name):
        path = OUT / name
        if not path.exists():
            original = (ROOT if name.startswith('platform/') else SOURCE) / name
            row = overrides.get(str(original))
            src = Path(row['path']) if row else original
            if row:
                assert hashlib.sha256(src.read_bytes()).hexdigest() == row['sha256']
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, path)
        originals[name] = path.read_text()
        return originals[name]

    def write(name, text):
        (OUT / name).write_text(text)

    name = 'components/resource/resourcesystem.cpp'
    s = read(name)
    # The unchanged upstream cache retains external owners only when expiry is
    # positive. Keep a small, bounded grace interval, including restored zero
    # settings, without changing a widely instantiated inline template/ABI.
    marker = 'namespace Resource\n{\n'
    assert s.count(marker) == 1
    s = s.replace(marker, marker + '''
    namespace
    {
        double liveResourceExpiry(double requested)
        {
#if defined(__PSL1GHT__)
            // Zero expiry drops even live lookup keys in GenericObjectCache.
            // One short grace interval preserves sharing; unused entries still
            // expire on the next update. NIF parsing buffers remain zero expiry.
            return std::max(0.05, requested);
#else
            return requested;
#endif
        }
    }
''')
    s = s.replace('        mNifFileManager =', '        expiryDelay = liveResourceExpiry(expiryDelay);\n        mNifFileManager =', 1)
    s = s.replace('void ResourceSystem::setExpiryDelay(double expiryDelay)\n    {',
                  'void ResourceSystem::setExpiryDelay(double expiryDelay)\n    {\n        expiryDelay = liveResourceExpiry(expiryDelay);')
    s = s.replace('        mResourceManagers.push_back(resourceMgr);', '''#if defined(__PSL1GHT__)
        // Physics and terrain managers register after construction and receive
        // the raw settings value. Give them the same effective expiry as the
        // core managers, just as setExpiryDelay does for later settings changes.
        if (resourceMgr != mNifFileManager.get())
            resourceMgr->setExpiryDelay(mSceneManager->getExpiryDelay());
#endif
        mResourceManagers.push_back(resourceMgr);''')
    write(name, s)

    name = 'apps/openmw/mwworld/scene.cpp'
    s = read(name)
    s = s.replace('        static OpenMWPS3::World::ExteriorWorkingSet workingSet;', '''        // Revisit cleanup also runs after delayed render owners have released
        // their references, even if this update retires no additional object.
        static float resourceSweepElapsed = 0.f;
        resourceSweepElapsed += std::clamp(duration, 0.f, 0.5f);
        static OpenMWPS3::World::ExteriorWorkingSet workingSet;''')
    a = s.index('        const auto reclaimRetired = [&]()')
    b = s.index('\n        struct ActivationCandidate', a)
    s = s[:a] + '''        const auto reclaimRetired = [&]()
        {
            unrefsFlushed += mRendering.flushUnrefQueueAndWait();
            // Preserve live template/image keys and shared states. Clearing all
            // keys reloads duplicates while visible instances retain originals.
            mRendering.getResourceSystem()->updateCache(mRendering.getReferenceTime());
            const auto nativeResources = OpenMWPS3::OSG::pruneNativeWorldResourceCache();
            nativeGeometryResidents += nativeResources.geometryResidents;
            nativeTextureResidents += nativeResources.textureResidents;
            allocatorTrimResult = malloc_trim(0);
            resourceSweepElapsed = 0.f;
        };
        if (retired != 0 || resourceSweepElapsed >= 0.5f)
            reclaimRetired();
''' + s[b:]
    a = s.index('                    const auto cleared = OpenMWPS3::OSG::clearNativeWorldResourceCache();', a)
    b = s.index('                    reportPs3ExteriorTransition("reclaim_end"', a)
    s = s[:a] + '                    reclaimRetired();\n' + s[b:]
    a = s.index('    void Scene::changeCellGrid(')
    b = s.index('    void Scene::', a + 12)
    grid = s[a:b]
    old = '''            const OpenMWPS3::OSG::NativeWorldResourceCacheClear nativeResources
                = OpenMWPS3::OSG::clearNativeWorldResourceCache();'''
    assert grid.count(old) == 1
    grid = grid.replace(old, '''            // A moving exterior grid retains overlapping cells. Their live
            // resource identities and GPU uploads must survive the crossing.
            if (!departingInterior)
            {
                mRendering.flushUnrefQueueAndWait();
                mRendering.getResourceSystem()->updateCache(mRendering.getReferenceTime());
            }
            const OpenMWPS3::OSG::NativeWorldResourceCacheClear nativeResources
                = departingInterior ? OpenMWPS3::OSG::clearNativeWorldResourceCache()
                                    : OpenMWPS3::OSG::pruneNativeWorldResourceCache();''')
    old = '''        if (trimDepartedCellResources)
            mRendering.getResourceSystem()->clearCache();'''
    assert grid.count(old) == 1
    grid = grid.replace(old, '''        if (trimDepartedCellResources)
        {
            if (departingInterior)
                mRendering.getResourceSystem()->clearCache();
            else
                mRendering.getResourceSystem()->updateCache(mRendering.getReferenceTime());
        }''')
    s = s[:a] + grid + s[b:]
    write(name, s)

    name = 'platform/ps3/osg/OsgNativeResourceSink.hpp'
    s = read(name).replace('#include <osg/Image>', '#include <osg/Image>\n#include <osg/observer_ptr>')
    assert s.count('osg::ref_ptr<const osg::Image> image;') == 1
    s = s.replace('osg::ref_ptr<const osg::Image> image;', '''// Native pixels are uploaded synchronously. Retaining the source image
            // here keeps the CPU image cache alive forever after scene unload.
            osg::observer_ptr<const osg::Image> image;''')
    write(name, s)

    name = 'platform/ps3/osg/OsgNativeResourceSink.cpp'
    s = read(name)
    old = '''            if (!entry.image.valid() && destination == nullptr)
                destination = &entry;'''
    assert s.count(old) == 1
    s = s.replace(old, '''            if (!entry.image.valid()
                && (entry.handle == InvalidNativeResource || entry.handle != protectedHandle))
            {
                // An expired weak identity can still own a GPU handle. Release
                // it before recycling the slot, including budget-failed uploads.
                if (entry.handle != InvalidNativeResource)
                {
                    mBackend.releaseTexture(entry.handle);
                    mStats.residentTextureBytes -= entry.nativeBytes;
                    --mStats.textureResidents;
                    ++mStats.textureInvalidations;
                    entry = {};
                }
                if (destination == nullptr)
                    destination = &entry;
            }''')
    s = s.replace('(entry.image.valid() && entry.image->referenceCount() > 1)', 'entry.image.valid()')
    write(name, s)
    name = 'platform/ps3/osg/OsgNativeWorldBridge.cpp'
    s = read(name)
    a = s.index('            NativeWorldResourceCacheClear pruneResourceCache()')
    b = s.index('            NativeWorldResourceCacheClear clearResourceCache()', a)
    prune = s[a:b]
    prune = prune.replace('                return result;', '''                // Readback is diagnostic scratch, independent of live uploads.
                const auto frameBinding = Renderer::nativeFrameLifecycleBinding();
                if (frameBinding.lifecycle != nullptr)
                {
                    result.transientReadbackBytes = frameBinding.lifecycle->releaseTransientReadback();
                    result.transientReadbackReleased = result.transientReadbackBytes != 0;
                }
                return result;''')
    s = s[:a] + prune + s[b:]
    write(name, s)
    patch = ''.join(''.join(difflib.unified_diff(old.splitlines(True), (OUT / name).read_text().splitlines(True),
        fromfile='a/' + name, tofile='b/' + name)) for name, old in originals.items())
    (ROOT / 'overlays/openmw-0.51.0/wp1443-revisit-resources.patch').write_text(patch)
    (OUT / 'wp1443-source.json').write_text(json.dumps({name: hashlib.sha256((OUT/name).read_bytes()).hexdigest()
        for name in originals}, indent=2) + '\n')


if __name__ == '__main__':
    main()
