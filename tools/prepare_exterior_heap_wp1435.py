"""Retain live native resources and bound exterior streaming work."""
import difflib
import hashlib
import json
from pathlib import Path
from prepare_exterior_heap_wp1434 import replace

ROOT=Path(__file__).resolve().parents[1]
BULLET=Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE=ROOT/'artifacts/diagnostics/wp1434-exterior-heap-nativepack-v1/candidate-identity.json'
BASE_SHA='1b8395e2cf6202fd024186fa8c475551af5c64662916f23bf85f98e166e900f0'
AUDIT=ROOT/'reports/renderer/wp1434-exterior-heap-link-audit-v1.json'
OUT=ROOT/'artifacts/diagnostics/wp1435-exterior-heap-source-v1'
HEADER='platform/ps3/world/ExteriorStreamingWork.hpp'
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def scene(text):
    text=replace(text,'#include <platform/ps3/world/ExteriorStreamingPolicy.hpp>',
        '#include <platform/ps3/world/ExteriorStreamingPolicy.hpp>\n#include <platform/ps3/world/ExteriorStreamingWork.hpp>')
    text=replace(text,'openmw_ps3_w1434_exterior_transition.txt','openmw_ps3_w1435_exterior_transition.txt')
    text=replace(text,'''        mPs3ExteriorResidencyElapsed += duration;
        if (mPs3ExteriorResidencyElapsed < ps3ExteriorResidencyUpdateSeconds)
            return;

        const Ptr player = mWorld.getPlayerPtr();
        const osg::Vec3f position = player.getRefData().getPosition().asVec3();''', '''        const Ptr player = mWorld.getPlayerPtr();
        const osg::Vec3f position = player.getRefData().getPosition().asVec3();
        mPs3ExteriorResidencyElapsed += duration;
        const osg::Vec3f wakeMoved = position - mPs3ExteriorResidencyLastPosition;
        if (mPs3ExteriorResidencyPositionInitialized
            && OpenMWPS3::World::ExteriorStreamingRetry::moved(wakeMoved.x(), wakeMoved.y()))
            mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds;
        if (mPs3ExteriorResidencyElapsed < ps3ExteriorResidencyUpdateSeconds)
            return;''')
    text=replace(text,'''                    mPs3ExteriorResidencyElapsed = 0.0F;
                    return;''', '''                    mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds
                        - OpenMWPS3::World::ExteriorStreamingRetry::BlockedSeconds;
                    return;''')
    text=replace(text,'''        const auto reclaimRetired = [&]()
        {
            const OpenMWPS3::OSG::NativeWorldResourceCacheClear nativeResources
                = OpenMWPS3::OSG::clearNativeWorldResourceCache();
            nativeGeometryResidents = nativeResources.geometryResidents;
            nativeTextureResidents = nativeResources.textureResidents;
            unrefsFlushed = mRendering.flushUnrefQueueAndWait();
            mRendering.getResourceSystem()->clearCache();
            allocatorTrimResult = malloc_trim(0);
        };''', '''        const auto reclaimRetired = [&]()
        {
            // Drop retired CPU owners first; only orphaned native resources
            // should be released. Keep visible geometry, textures and programs.
            unrefsFlushed += mRendering.flushUnrefQueueAndWait();
            mRendering.getResourceSystem()->clearCache();
            const auto nativeResources = OpenMWPS3::OSG::pruneNativeWorldResourceCache();
            nativeGeometryResidents += nativeResources.geometryResidents;
            nativeTextureResidents += nativeResources.textureResidents;
            allocatorTrimResult = malloc_trim(0);
        };''')
    sort='''        std::stable_sort(candidates.begin(), candidates.end(),
            [](const ActivationCandidate& left, const ActivationCandidate& right) {
                if (left.nearMixedDetail != right.nearMixedDetail)
                    return left.nearMixedDetail;
                if (left.cameraVisibleFar != right.cameraVisibleFar)
                    return left.cameraVisibleFar;
                return left.distanceSquared < right.distanceSquared;
            });'''
    text=replace(text,sort,'')
    text=replace(text,'        std::vector<ActivationCandidate> candidates;', '''        const auto candidateLess = [](const ActivationCandidate& left, const ActivationCandidate& right) {
            if (left.nearMixedDetail != right.nearMixedDetail) return left.nearMixedDetail;
            if (left.cameraVisibleFar != right.cameraVisibleFar) return left.cameraVisibleFar;
            return left.distanceSquared < right.distanceSquared;
        };
        OpenMWPS3::World::ExteriorCandidateQueue<ActivationCandidate, 8,
            decltype(candidateLess)> candidates(candidateLess);''')
    text=replace(text,'                candidates.push_back(\n','                candidates.push(\n')
    text=text.replace('static_cast<unsigned int>(candidates.size())','static_cast<unsigned int>(candidates.eligible())')
    text=replace(text,'''        if (retired != 0 || activated != 0 || memoryBlocked)
        {''', '''        mPs3ExteriorResidencyElapsed = OpenMWPS3::World::ExteriorStreamingRetry::elapsedAfter(
            memoryBlocked, activated, retired, ps3ExteriorResidencyUpdateSeconds);
        if (retired != 0 || activated != 0 || memoryBlocked)
        {''')
    return text.replace('OPENMW_PS3_WP1434_', 'OPENMW_PS3_WP1435_')

def sink_header(text):
    return replace(text,'        void clear();','        void clear();\n        void pruneUnused();')

def sink(text):
    return replace(text,'    void OsgNativeResourceSink::clear()\n', '''    void OsgNativeResourceSink::pruneUnused()
    {
        bool geometryRemoved = false;
        bool textureRemoved = false;
        for (std::size_t index = 0; index < mGeometryScanLength; ++index)
        {
            GeometryEntry& entry = mGeometry[index];
            // A drawable can be cached for several primitive sets. Parentage,
            // not its refcount, distinguishes these retained entries from a
            // geometry that is still attached to a scene or mesh template.
            if (entry.handle == InvalidNativeResource
                || (entry.geometry.valid() && entry.geometry->getNumParents() != 0))
                continue;
            mBackend.releaseGeometry(entry.handle);
            mStats.residentGeometryBytes -= std::min(mStats.residentGeometryBytes, entry.nativeBytes);
            --mStats.geometryResidents;
            ++mStats.geometryInvalidations;
            entry = {};
            geometryRemoved = true;
        }
        for (std::size_t index = 0; index < mTextureScanLength; ++index)
        {
            TextureEntry& entry = mTextures[index];
            if (entry.handle == InvalidNativeResource
                || (entry.image.valid() && entry.image->referenceCount() > 1))
                continue;
            mBackend.releaseTexture(entry.handle);
            mStats.residentTextureBytes -= std::min(mStats.residentTextureBytes, entry.nativeBytes);
            --mStats.textureResidents;
            ++mStats.textureInvalidations;
            entry = {};
            textureRemoved = true;
        }
        // Invalidate lookup accelerators, not surviving resource handles.
        if (geometryRemoved) mGeometryFront.fill(0);
        if (textureRemoved) mTextureFront.fill(0);
    }

    void OsgNativeResourceSink::clear()
''')

def bridge_header(text):
    return replace(text,'    NativeWorldResourceCacheClear clearNativeWorldResourceCache();',
        '    NativeWorldResourceCacheClear clearNativeWorldResourceCache();\n'
        '    // Remove orphaned resources after retired scene/template owners are released.\n'
        '    NativeWorldResourceCacheClear pruneNativeWorldResourceCache();')

def bridge(text):
    text=replace(text,'            NativeWorldResourceCacheClear clearResourceCache()\n', '''            NativeWorldResourceCacheClear pruneResourceCache()
            {
                std::lock_guard lock(mMutex);
                NativeWorldResourceCacheClear result;
                if (!mResourceSink) return result;
                const auto before = mResourceSink->stats();
                mResourceSink->pruneUnused();
                const auto after = mResourceSink->stats();
                result.sinkPresent = true;
                result.geometryResidents = before.geometryResidents - after.geometryResidents;
                result.textureResidents = before.textureResidents - after.textureResidents;
                result.geometryNativeBytes = before.residentGeometryBytes - after.residentGeometryBytes;
                result.textureNativeBytes = before.residentTextureBytes - after.residentTextureBytes;
                return result;
            }

            NativeWorldResourceCacheClear clearResourceCache()
''')
    return replace(text,'    NativeWorldResourceCacheClear clearNativeWorldResourceCache()\n', '''    NativeWorldResourceCacheClear pruneNativeWorldResourceCache()
    {
        std::lock_guard lock(sBridgeMutex);
        return sCallback ? sCallback->pruneResourceCache() : NativeWorldResourceCacheClear {};
    }

    NativeWorldResourceCacheClear clearNativeWorldResourceCache()
''')

TRANSFORMS={
    'apps/openmw/mwworld/scene.cpp':scene,
    'platform/ps3/osg/OsgNativeResourceSink.cpp':sink,
    'platform/ps3/osg/OsgNativeResourceSink.hpp':sink_header,
    'platform/ps3/osg/OsgNativeWorldBridge.cpp':bridge,
    'platform/ps3/osg/OsgNativeWorldBridge.hpp':bridge_header,
}

def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes()); files=[]; patches=[]
    for relative,transform in TRANSFORMS.items():
        root=relative.startswith('platform/')
        mapping=base['retained_root_controls'] if root else base['engine_applied_copies']
        destination=str(ROOT/relative) if root else next(p for p in mapping if p.endswith('/'+relative))
        old=mapping.get(destination,dict(path=destination,sha256=digest(destination))) if root else mapping[destination]
        original=Path(old['path']); assert digest(original)==old['sha256']
        unit=next(u for u in base['units'] if u['target'].endswith('/'+Path(relative).with_suffix('.cpp.obj').name))
        before=original.read_text(); after=transform(before)
        row=dict(group='root' if root else 'engine',relative=relative,destination=destination,
            original=str(original),original_sha256=digest(original),build=unit['build'],target=unit['target'],archive=unit['archive'])
        for role,content in [('control',before),('candidate',after)]:
            p=OUT/role/relative; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(content.encode())
            row[role]=str(p); row[role+'_sha256']=digest(p)
        files.append(row)
        patches.append(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
            fromfile='a/'+relative,tofile='b/'+relative)))
    patch=ROOT/'overlays/openmw-0.51.0/wp1435-ps3-live-streaming-cache.patch'; assert not patch.exists()
    patch.write_bytes(''.join(patches).encode())
    helper=OUT/'helper'/HEADER; helper.parent.mkdir(parents=True); helper.write_bytes((ROOT/HEADER).read_bytes())
    destinations={r['destination'] for r in files}
    targets=[u['target'] for u in base['units'] if destinations.intersection(u['dependency_paths'])]
    assert len(targets)==4
    record=dict(work_package='WP-1435',baseline=str(BASE),baseline_sha256=BASE_SHA,files=files,
        helper=str(helper),helper_sha256=digest(helper),affected_targets=targets,
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        candidate_queue_capacity=8,blocked_retry_seconds=0.5,movement_wake_distance=64,
        live_native_cache_preserved=True,admission_policy_unchanged=True,
        runtime_tested=False,physical_ps3_tested=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
    print('WP1435_SOURCE_READY units=4 live_cache_pruning=1 bounded_queue=8')

if __name__=='__main__': main()
