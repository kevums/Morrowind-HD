"""Retain the menu-booting WP1427 process layout; move only EPA scratch to the heap."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BULLET=Path('/home/kevums/.cache/openmw-ps3/wp415-bullet-3.17')
BASE=ROOT/'artifacts/diagnostics/wp1427-bullet-sweep-nativepack-v1/candidate-identity.json'
BASE_SHA='d7c73a0f9e9113b2cdbc976433d185c3a82c61f14cd0397c618eb8da2f693a04'
AUDIT=ROOT/'reports/renderer/wp1427-bullet-sweep-link-audit-v1.json'
OUT=ROOT/'artifacts/diagnostics/wp1429-epa-heap-source-v1'
HEADER='platform/ps3/diagnostics/BulletSweepTrace.hpp'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def transform(text):
    anchor='#include <platform/ps3/diagnostics/BulletSweepTrace.hpp>\n'
    assert text.count(anchor)==1 and text.count('\t\t\tEPA epa;')==1
    text=text.replace(anchor,anchor+'''#if defined(__PSL1GHT__)
#include "LinearMath/btAlignedAllocator.h"
#include <memory>
#include <new>
#endif
''')
    return text.replace('\t\t\tEPA epa;', '''#if defined(__PSL1GHT__)
            // The PS3 loader provides a 64 KiB main stack. EPA's fixed face and
            // vertex arrays alone occupied most of it at this nested call site.
            // Keep each query's storage private, aligned, and exception-safe.
            struct EpaDeleter
            {
                void operator()(EPA* value) const
                {
                    value->~EPA();
                    btAlignedFree(value);
                }
            };
            void* const memory = btAlignedAlloc(sizeof(EPA), 16);
            if (!memory)
                throw std::bad_alloc();
            std::unique_ptr<EPA, EpaDeleter> storage(new (memory) EPA);
            EPA& epa = *storage;
#else
\t\t\tEPA epa;
#endif''')

def main():
    assert not OUT.exists() and digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    unit=next(u for u in base['units'] if 'btGjkEpa2' in u['target'])
    destination=next(p for p in base['engine_applied_copies'] if p.endswith('/btGjkEpa2.cpp'))
    old=base['engine_applied_copies'][destination]; original=Path(old['path'])
    assert digest(original)==old['sha256']
    before=original.read_text(); after=transform(before)
    relative='BulletCollision/NarrowPhaseCollision/btGjkEpa2.cpp'
    row=dict(group='bullet',relative=relative,destination=destination,original=str(original),
        original_sha256=digest(original),build=unit['build'],target=unit['target'],archive=unit['archive'])
    for role,text in [('control',before),('candidate',after)]:
        p=OUT/role/'bullet'/relative; p.parent.mkdir(parents=True); p.write_bytes(text.encode())
        row[role]=str(p); row[role+'_sha256']=digest(p)
    patch=ROOT/'overlays/bullet-3.17/wp1429-ps3-epa-heap.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
        fromfile='a/'+relative,tofile='b/'+relative)).encode())
    helper=OUT/'helper'/HEADER; helper.parent.mkdir(parents=True); helper.write_bytes((ROOT/HEADER).read_bytes())
    result=dict(work_package='WP-1429',baseline=str(BASE),baseline_sha256=BASE_SHA,files=[row],
        helper=str(helper),helper_sha256=digest(helper),preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        process_parameters_unchanged_from_wp1427=True,collision_operations_retained=True,hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1429_SOURCE_READY units=1 heap_epa=1 process_header_added=0',flush=True)

if __name__=='__main__': main()
