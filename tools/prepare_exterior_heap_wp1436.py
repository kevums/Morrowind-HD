"""Keep exterior near-object streaming responsive and replace farther residents."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BULLET = Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE = ROOT/'artifacts/diagnostics/wp1435-exterior-heap-nativepack-v1/candidate-identity.json'
BASE_SHA = 'f9b7877edfa1862c9d2e06b18eec287801f9f52286b99d026958a369b43ebd81'
AUDIT = ROOT/'reports/renderer/wp1435-exterior-heap-link-audit-v1.json'
OUT = ROOT/'artifacts/diagnostics/wp1436-exterior-heap-source-v1'
HEADER = 'platform/ps3/world/ExteriorStreamingWork.hpp'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(text, a, b):
    assert text.count(a) == 1, (a, text.count(a))
    return text.replace(a, b)

def transform(text):
    text = replace(text, 'openmw_ps3_w1435_exterior_transition.txt',
        'openmw_ps3_w1436_exterior_transition.txt')
    text = replace(text, """                    mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds
                        - OpenMWPS3::World::ExteriorStreamingRetry::BlockedSeconds;
                    return;""", """                    mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds
                        - OpenMWPS3::World::ExteriorStreamingRetry::BlockedSeconds;
                    // Consume this movement wake even when no references need work.
                    mPs3ExteriorResidencyLastPosition = position;
                    return;""")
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
    patch = ROOT/'overlays/openmw-0.51.0/wp1436-ps3-streaming-idle-wake.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+relative, tofile='b/'+relative)).encode())
    helper = OUT/'helper'/HEADER; helper.parent.mkdir(parents=True)
    helper.write_bytes((ROOT/HEADER).read_bytes())
    result = dict(work_package='WP-1436', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=[row], helper=str(helper), helper_sha256=digest(helper),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        pressure_batch=4, update_seconds=0.05, batch_microseconds=3000, replacement_batch=8,
        admission_policy_unchanged=True, process_parameters_unchanged=True,
        epa_heap_fix_retained=True, hardware_fix_verified=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1436_SOURCE_READY nearest_replacement=1 faster_streaming=1 units=1')

if __name__ == '__main__': main()
