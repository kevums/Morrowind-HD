"""Keep exterior near-object streaming responsive and replace farther residents."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BULLET = Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE = ROOT/'artifacts/diagnostics/wp1433-exterior-heap-nativepack-v1/candidate-identity.json'
BASE_SHA = 'e04dab78fd0c499d524f7c162abf3c572d8e6e26490fe6e1ce629e9fe14f74a8'
AUDIT = ROOT/'reports/renderer/wp1433-exterior-heap-link-audit-v1.json'
OUT = ROOT/'artifacts/diagnostics/wp1434-exterior-heap-source-v1'
HEADER = 'platform/ps3/world/ExteriorStreamingPolicy.hpp'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)

def transform(text):
    text = replace(text, '#include <platform/ps3/world/ExteriorHeapBudget.hpp>',
        '#include <platform/ps3/world/ExteriorHeapBudget.hpp>\n#include <platform/ps3/world/ExteriorStreamingPolicy.hpp>')
    text = replace(text, 'constexpr float ps3ExteriorResidencyUpdateSeconds = 0.25F;',
        'constexpr float ps3ExteriorResidencyUpdateSeconds = OpenMWPS3::World::ExteriorStreamingPolicy::UpdateSeconds;')
    text = replace(text, 'openmw_ps3_w1433_exterior_transition.txt', 'openmw_ps3_w1434_exterior_transition.txt')
    text = replace(text, 'void Scene::updatePs3ExteriorReferenceResidency(float duration)\n    {\n        if (mPs3ExteriorReferences.empty())',
        'void Scene::updatePs3ExteriorReferenceResidency(float duration)\n    {\n        if (mPs3ExteriorReferences.empty() || !mCurrentCell || !mCurrentCell->isExterior())')
    text = replace(text, '                    && !cameraViewRebalance && !stationaryNearOnly)\n',
        '                    && !cameraViewRebalance && !stationaryNearOnly && !stationaryLocalCandidate)\n')
    # A shifted 3x3 grid also leaves resource cache references behind. Reclaim
    # them at the established loading boundary just like an interior exit.
    text = replace(text, '''            || (ps3ExteriorActiveGridRadius == 0
                && departedExteriorCellUnloaded);''', '''            || departedExteriorCellUnloaded;''')
    text = replace(text, '''        if (retired != 0)
        {
            const OpenMWPS3::OSG::NativeWorldResourceCacheClear nativeResources''', '''        const auto reclaimRetired = [&]()
        {
            const OpenMWPS3::OSG::NativeWorldResourceCacheClear nativeResources''')
    text = replace(text, '''            allocatorTrimResult = malloc_trim(0);
        }

        struct ActivationCandidate''', '''            allocatorTrimResult = malloc_trim(0);
        };
        if (retired != 0)
            reclaimRetired();

        struct ActivationCandidate''')
    text = replace(text, '''        unsigned int heapAdmitted = 0;
        for (const ActivationCandidate& candidate : candidates)''', '''        unsigned int heapAdmitted = 0;
        unsigned int pressureRetired = 0;
        using Streaming = OpenMWPS3::World::ExteriorStreamingPolicy;
        const auto batchStarted = std::chrono::steady_clock::now();
        for (const ActivationCandidate& candidate : candidates)''')
    text = replace(text, '''            if (!admitted)
            {
                memoryBlocked = true;
                break;
            }
            Ps3ExteriorReferenceResidency& reference''', '''            if (!admitted && !distantCandidate && pressureRetired == 0)
            {
                // Reuse the resident budget for the closest missing reference.
                // Do not remove actors, the tutorial collision skeleton, or
                // similarly near objects. Retired references remain registered.
                for (unsigned int count = 0; count < Streaming::ReplacementBatch; ++count)
                {
                    auto* farthest = static_cast<Ps3ExteriorReferenceResidency*>(nullptr);
                    float farthestSquared = 0.0F;
                    for (auto& resident : mPs3ExteriorReferences)
                    {
                        if (!resident.mResident || !mActiveCells.contains(resident.mCell))
                            continue;
                        const float d = distanceSquared(resident.mPtr);
                        if (d > farthestSquared && Streaming::canReplace(d, candidate.distanceSquared,
                            resident.mPtr.getClass().isActor(), ps3ExteriorCollisionSkeleton(resident.mPtr)))
                        {
                            farthest = &resident;
                            farthestSquared = d;
                        }
                    }
                    if (!farthest)
                        break;
                    std::printf("OPENMW_PS3_WP1434_STREAM_REPLACE schema=1 id=%s distance=%.3f "
                        "pending_distance=%.3f player_x=%.3f player_y=%.3f\\n",
                        ps3ReferenceIdText(farthest->mPtr), static_cast<double>(std::sqrt(farthestSquared)),
                        static_cast<double>(std::sqrt(candidate.distanceSquared)),
                        static_cast<double>(position.x()), static_cast<double>(position.y()));
                    removeObjectFromScene(farthest->mPtr);
                    ++pressureRetired;
                    ++retired;
                }
                if (pressureRetired != 0)
                {
                    reclaimRetired();
                    // Same WP1433 memory floor; eviction never grants admission.
                    admitted = heapBudget.admit(activationMemoryFloor);
                    if (admitted)
                        ++heapAdmitted;
                    reportPs3ExteriorTransition("stream_replace", 0, pressureRetired,
                        admitted ? 1U : 0U, static_cast<unsigned int>(candidates.size()), activationMemoryFloor);
                }
            }
            if (!admitted)
            {
                memoryBlocked = true;
                break;
            }
            Ps3ExteriorReferenceResidency& reference''')
    text = replace(text, '''            // Resample after each actual object under memory pressure.
            if (heapAdmitted != 0 && activated >= heapBudget.PressureBatch)
                break;''', '''            // Every object is admitted independently. Stop the batch between
            // insertions when the wall-clock budget or pressure cap is reached.
            const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now() - batchStarted).count();
            if (Streaming::batchComplete(activated, heapAdmitted != 0, elapsed))
                break;''')
    text = text.replace('OPENMW_PS3_WP1433_BUDGET_', 'OPENMW_PS3_WP1434_BUDGET_')
    text = replace(text, '                heapBudget.PressureBatch,\n', '                Streaming::PressureBatch,\n')
    return text

def main():
    assert not OUT.exists() and digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    relative = 'apps/openmw/mwworld/scene.cpp'
    destination = next(p for p in base['engine_applied_copies'] if p.endswith('/'+relative))
    old = base['engine_applied_copies'][destination]
    original = Path(old['path']); assert digest(original) == old['sha256']
    unit = next(u for u in base['units'] if u['target'].endswith('/mwworld/scene.cpp.obj'))
    before = original.read_text(); after = transform(before)
    row = dict(group='engine', relative=relative, destination=destination,
        original=str(original), original_sha256=digest(original), build=unit['build'],
        target=unit['target'], archive=unit['archive'])
    for role, content in [('control', before), ('candidate', after)]:
        p = OUT/role/relative; p.parent.mkdir(parents=True); p.write_bytes(content.encode())
        row[role] = str(p); row[role+'_sha256'] = digest(p)
    patch = ROOT/'overlays/openmw-0.51.0/wp1434-ps3-exterior-streaming.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+relative, tofile='b/'+relative)).encode())
    helper = OUT/'helper'/HEADER; helper.parent.mkdir(parents=True)
    helper.write_bytes((ROOT/HEADER).read_bytes())
    result = dict(work_package='WP-1434', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=[row], helper=str(helper), helper_sha256=digest(helper),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        pressure_batch=4, update_seconds=0.05, batch_microseconds=3000, replacement_batch=8,
        admission_policy_unchanged=True, process_parameters_unchanged=True,
        epa_heap_fix_retained=True, hardware_fix_verified=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1434_SOURCE_READY nearest_replacement=1 faster_streaming=1 units=1')

if __name__ == '__main__': main()
