"""Bounded reuse of existing malloc capacity for ongoing near-object admission."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BULLET = Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE = ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-nativepack-v1/candidate-identity.json'
BASE_SHA = '1c3cee3686562e2d96a6df20e95745ff2be6102c19878452eb2fc8ea71cb00e0'
AUDIT = ROOT/'reports/renderer/wp1430-exterior-recovery-link-audit-v1.json'
OUT = ROOT/'artifacts/diagnostics/wp1432-exterior-heap-source-v1'
HEADER = 'platform/ps3/world/ExteriorHeapSegments.hpp'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)

def transform(text):
    text = replace(text, '#include <platform/ps3/world/ExteriorTransitionRecovery.hpp>',
        '#include <platform/ps3/world/ExteriorTransitionRecovery.hpp>\n#include <platform/ps3/world/ExteriorHeapSegments.hpp>')
    text = replace(text, '    OpenMWPS3::World::ExteriorTransitionRecovery& ps3ExteriorRecovery()', '''    struct Ps3ExteriorHeapBackend
    {
        OpenMWPS3::World::ExteriorHeapSnapshot sample() const
        {
            Ps3SceneInsertMemoryInfo memory {};
            const int result = queryPs3SceneInsertMemory(&memory);
            const auto heap = mallinfo();
            return { result, memory.available,
                static_cast<std::uint64_t>(heap.arena), static_cast<std::uint64_t>(heap.hblkhd),
                static_cast<std::uint64_t>(heap.fordblks) };
        }
        void* allocate(std::size_t bytes) const { return std::malloc(bytes); }
        void release(void* memory) const { std::free(memory); }
    };

    OpenMWPS3::World::ExteriorTransitionRecovery& ps3ExteriorRecovery()''')
    text = replace(text, 'openmw_ps3_w1430_exterior_transition.txt', 'openmw_ps3_w1432_exterior_transition.txt')
    text = replace(text, '        for (const ActivationCandidate& candidate : candidates)\n', '''        Ps3ExteriorHeapBackend heapBackend;
        OpenMWPS3::World::ExteriorHeapReserve<Ps3ExteriorHeapBackend> heapReserve(heapBackend);
        unsigned int heapAdmitted = 0;
        for (const ActivationCandidate& candidate : candidates)
''')
    text = replace(text, '            if (!admission.allowed)\n', '''            bool admitted = admission.allowed;
            if (!admitted && !distantCandidate)
            {
                admitted = heapReserve.admit(activationMemoryFloor);
                if (admitted)
                    ++heapAdmitted;
                else
                {
                    static unsigned int rejectedReports = 0;
                    if (rejectedReports++ < 16)
                        std::printf("OPENMW_PS3_WP1432_HEAP_REJECT schema=1 reason=%u kernel=%u\\n",
                            static_cast<unsigned int>(heapReserve.rejection()), availableBeforeActivation);
                }
            }
            if (!admitted)
''')
    text = replace(text, '''            ++activated;
        }

        if (retired != 0 || activated != 0 || memoryBlocked)''', '''            ++activated;
            // Keep pressure batches shorter while retaining the actual reserve
            // until every insertion and diagnostic in this update has finished.
            if (heapReserve.held() && activated >= heapReserve.PressureBatch)
                break;
        }
        if (heapAdmitted != 0)
        {
            reportPs3ExteriorTransition("heap_reserved", 0, 0, heapAdmitted,
                static_cast<unsigned int>(candidates.size()), ps3ExteriorActivationMemoryFloorBytes);
            std::printf("OPENMW_PS3_WP1432_HEAP_ADMISSION schema=1 activated=%u "
                "guard_bytes=%u kernel_minimum=%u held=%u batch_limit=%u player_x=%.3f player_y=%.3f\\n",
                heapAdmitted, heapReserve.bytesHeld(), heapReserve.KernelMinimum,
                heapReserve.held() ? 1U : 0U, heapReserve.PressureBatch,
                static_cast<double>(position.x()), static_cast<double>(position.y()));
        }

        if (retired != 0 || activated != 0 || memoryBlocked)''')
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
    patch = ROOT/'overlays/openmw-0.51.0/wp1432-ps3-exterior-heap-reserve.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+relative, tofile='b/'+relative)).encode())
    helper = OUT/'helper'/HEADER; helper.parent.mkdir(parents=True)
    helper.write_bytes((ROOT/HEADER).read_bytes())
    result = dict(work_package='WP-1432', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=[row], helper=str(helper), helper_sha256=digest(helper),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        kernel_only_near_reserve=8388608, guarded_kernel_minimum=4194304,
        contiguous_heap_reserve=2097152, far_reserve_unchanged=True,
        process_parameters_unchanged=True, epa_heap_fix_retained=True,
        hardware_fix_verified=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1432_SOURCE_READY guarded_near_admission=1 far_unchanged=1 units=1')

if __name__ == '__main__': main()
