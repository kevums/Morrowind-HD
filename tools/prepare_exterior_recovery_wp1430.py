"""One bounded exterior admission recovery; keep WP1429 collision and process layout."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BULLET=Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE=ROOT/'artifacts/diagnostics/wp1429-epa-heap-nativepack-v1/candidate-identity.json'
BASE_SHA='2b3544560eedbca71c3c0f79792261a83f985ef0287563d26087ae11812e9460'
AUDIT=ROOT/'reports/renderer/wp1429-epa-heap-link-audit-v1.json'
OUT=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-source-v1'
HEADER='platform/ps3/world/ExteriorTransitionRecovery.hpp'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b)

def transform(text):
    text=replace(text,'#include <platform/ps3/world/CellLoadTrace.hpp>',
        '#include <platform/ps3/world/CellLoadTrace.hpp>\n#include <platform/ps3/world/ExteriorTransitionRecovery.hpp>')
    anchor='    OpenMWPS3::Diagnostic::CellLoadTrace::Memory samplePs3CellLoadMemory()'
    helper=r'''    OpenMWPS3::World::ExteriorTransitionRecovery& ps3ExteriorRecovery()
    {
        static OpenMWPS3::World::ExteriorTransitionRecovery recovery;
        return recovery;
    }

    // Small bounded hardware record, independent of the first-interior trace.
    // Avoid repeated file I/O for an unchanged blocked or suspended state.
    void reportPs3ExteriorTransition(const char* stage, unsigned int residents = 0,
        unsigned int dormant = 0, unsigned int activated = 0, unsigned int pending = 0,
        unsigned int floor = 0)
    {
        static unsigned int sequence = 0, generation = ~0U, samples = 0, lost = 0;
        static unsigned int lastResidents = ~0U, lastDormant = ~0U;
        static const char* lastStage = nullptr;
        static bool opened = false;
        const auto currentGeneration = ps3ExteriorRecovery().generation();
        if (generation != currentGeneration)
        {
            generation = currentGeneration;
            samples = 0;
            lastStage = nullptr;
        }
        if (sequence >= 512 || samples >= 64
            || (stage == lastStage && residents == lastResidents && dormant == lastDormant && activated == 0))
            return;
        lastStage = stage;
        lastResidents = residents;
        lastDormant = dormant;
        ++samples;
        const int savedErrno = errno;
        Ps3SceneInsertMemoryInfo memory {};
        const int result = queryPs3SceneInsertMemory(&memory);
        const struct mallinfo heap = mallinfo();
        char line[512];
        const int size = std::snprintf(line, sizeof(line),
            "OPENMW_PS3_EXTERIOR_TRANSITION schema=1 sequence=%u generation=%u stage=%s "
            "residents=%u dormant=%u activated=%u pending=%u floor=%u "
            "sampled_us=%lld query=%d kernel_free=%u arena=%d allocated=%d free=%d releasable=%d lost=%u\n",
            ++sequence, generation, stage, residents, dormant, activated, pending, floor,
            static_cast<long long>(sysGetSystemTime()), result, memory.available,
            heap.arena, heap.uordblks, heap.fordblks, heap.keepcost, lost);
        bool written = false;
        if (size > 0 && static_cast<std::size_t>(size) < sizeof(line))
        {
            if (std::FILE* file = std::fopen("/dev_hdd0/tmp/openmw_ps3_w1430_exterior_transition.txt", opened ? "ab" : "wb"))
            {
                opened = true;
                std::setvbuf(file, nullptr, _IONBF, 0);
                const bool complete = std::fwrite(line, 1, static_cast<std::size_t>(size), file)
                    == static_cast<std::size_t>(size);
                written = std::fclose(file) == 0 && complete;
            }
        }
        if (!written) ++lost;
        errno = savedErrno;
    }

'''
    text=replace(text,anchor,helper+anchor)
    text=replace(text,'''        if (mPs3ChargenWorldSuspended)
            return;

        mPs3ExteriorResidencyElapsed += duration;''','''        if (mPs3ChargenWorldSuspended)
        {
            reportPs3ExteriorTransition("suspended");
            return;
        }

        mPs3ExteriorResidencyElapsed += duration;''')
    old='''            if (queryPs3SceneInsertMemory(&memory) != 0
                || memory.available < activationMemoryFloor)
            {
                availableBeforeActivation = memory.available;
                memoryBlocked = true;
                break;
            }
            availableBeforeActivation = memory.available;'''
    new='''            const auto admission = ps3ExteriorRecovery().admit(activationMemoryFloor,
                [&]() {
                    const int result = queryPs3SceneInsertMemory(&memory);
                    return OpenMWPS3::World::ExteriorTransitionRecovery::Memory{ result, memory.available };
                },
                [&]() {
                    // The departing interior may still have deferred resources
                    // during grid construction. Retry their established cleanup
                    // once from the ordinary scene update, even with no retired
                    // exterior references. Never lower the admission reserve.
                    reportPs3ExteriorTransition("reclaim_begin", 0, 0, 0,
                        static_cast<unsigned int>(candidates.size()), activationMemoryFloor);
                    const auto cleared = OpenMWPS3::OSG::clearNativeWorldResourceCache();
                    nativeGeometryResidents += cleared.geometryResidents;
                    nativeTextureResidents += cleared.textureResidents;
                    unrefsFlushed += mRendering.flushUnrefQueueAndWait();
                    mRendering.getResourceSystem()->clearCache();
                    allocatorTrimResult = malloc_trim(0);
                    reportPs3ExteriorTransition("reclaim_end", 0, 0, 0,
                        static_cast<unsigned int>(candidates.size()), activationMemoryFloor);
                });
            availableBeforeActivation = admission.after.available;
            if (!admission.allowed)
            {
                memoryBlocked = true;
                break;
            }'''
    text=replace(text,old,new)
    text=replace(text,'''            Ps3SceneInsertMemoryInfo memoryAfter {};
            const s32 memoryAfterResult = queryPs3SceneInsertMemory(&memoryAfter);
            // Bounded, observational census:''','''            reportPs3ExteriorTransition(memoryBlocked ? "blocked" : "batch", residents,
                static_cast<unsigned int>(mPs3ExteriorReferences.size()) - residents, activated,
                static_cast<unsigned int>(candidates.size()), ps3ExteriorActivationMemoryFloorBytes);
            Ps3SceneInsertMemoryInfo memoryAfter {};
            const s32 memoryAfterResult = queryPs3SceneInsertMemory(&memoryAfter);
            // Bounded, observational census:''')
    text=replace(text,'''                    mPs3ExteriorResidencyElapsed = 0.0F;
                    return;''','''                    reportPs3ExteriorTransition("stationary_complete", residents,
                        static_cast<unsigned int>(mPs3ExteriorReferences.size()) - residents);
                    mPs3ExteriorResidencyElapsed = 0.0F;
                    return;''')
    anchor='        changePlayerCell(current, position, adjustPlayerPos);'
    text=replace(text,anchor,'''        changePlayerCell(current, position, adjustPlayerPos);
#if defined(__PSL1GHT__)
        // Explicit exterior entry must resume the near set independently of
        // movement thresholds, race-preview close, or the saved-game hook.
        ps3ExteriorRecovery().begin();
        mPs3StationaryLocalSettlingArmed = true;
        mPs3ExteriorResidencyPositionInitialized = false;
        mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds;
        reportPs3ExteriorTransition("exterior_ready");
#endif''')
    return text

def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    relative='apps/openmw/mwworld/scene.cpp'
    destination=next(p for p in base['engine_applied_copies'] if p.endswith('/'+relative))
    old=base['engine_applied_copies'][destination]; original=Path(old['path'])
    assert digest(original)==old['sha256']
    unit=next(u for u in base['units'] if u['target'].endswith('/mwworld/scene.cpp.obj'))
    before=original.read_text(); after=transform(before)
    row=dict(group='engine',relative=relative,destination=destination,original=str(original),
        original_sha256=digest(original),build=unit['build'],target=unit['target'],archive=unit['archive'])
    for role,text in [('control',before),('candidate',after)]:
        p=OUT/role/relative; p.parent.mkdir(parents=True); p.write_bytes(text.encode())
        row[role]=str(p); row[role+'_sha256']=digest(p)
    patch=ROOT/'overlays/openmw-0.51.0/wp1430-ps3-exterior-transition-recovery.patch'; assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
        fromfile='a/'+relative,tofile='b/'+relative)).encode())
    helper=OUT/'helper'/HEADER; helper.parent.mkdir(parents=True); helper.write_bytes((ROOT/HEADER).read_bytes())
    result=dict(work_package='WP-1430',baseline=str(BASE),baseline_sha256=BASE_SHA,files=[row],
        helper=str(helper),helper_sha256=digest(helper),preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        process_parameters_unchanged_from_wp1429=True,epa_heap_fix_retained=True,
        reserves_unchanged=True,one_recovery_per_exterior_entry=True,hardware_fix_verified=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1430_SOURCE_READY units=1 unchanged_reserves=1 bounded_recovery=1')

if __name__=='__main__': main()
