"""Retain the failed WP1431 evidence and build a new candidate over WP1430."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
def main():
    sources = [
        'tools/prepare_exterior_heap_wp1431.py', 'tools/check_exterior_heap_wp1431.py',
        'tools/check_exterior_trace_wp1431.py', 'tools/compile_exterior_heap_trace_wp1431.py',
        'tools/audit_exterior_heap_trace_wp1431.py', 'tools/build_exterior_heap_trace_wp1431.py',
        'tools/prepare_exterior_heap_native_wp1431.py', 'tools/audit_exterior_heap_isolation_wp1431.py',
        'tools/stage_exterior_heap_fixture_wp1431.py', 'tools/prepare_exterior_heap_selection_wp1431.py',
        'scripts/link-exterior-heap-wp1431.sh', 'scripts/finish-exterior-heap-native-wp1431.sh',
        'scripts/run-exterior-heap-rpcs3-wp1431.ps1', 'scripts/invoke-exterior-heap-wp1431.ps1',
    ]
    rows=[]
    for name in sources:
        src=ROOT/name; dst=ROOT/name.replace('1431','1432'); assert not dst.exists()
        text=src.read_text().replace('1431','1432').replace('ExteriorHeapReserve.hpp','ExteriorHeapSegments.hpp')
        text=text.replace('kernel_only_fallback_minimum=6291456','kernel_only_fallback_minimum=4194304')
        text=text.replace('guarded_kernel_minimum=6291456','guarded_kernel_minimum=4194304')
        if name.endswith('prepare_exterior_heap_wp1431.py'):
            text=text.replace('heapReserve.GuardBytes, heapReserve.KernelMinimum', 'heapReserve.bytesHeld(), heapReserve.KernelMinimum')
            text=text.replace('''                if (admitted)
                    ++heapAdmitted;
''', '''                if (admitted)
                    ++heapAdmitted;
                else
                {
                    static unsigned int rejectedReports = 0;
                    if (rejectedReports++ < 16)
                        std::printf("OPENMW_PS3_WP1432_HEAP_REJECT schema=1 reason=%u kernel=%u\\\\n",
                            static_cast<unsigned int>(heapReserve.rejection()), availableBeforeActivation);
                }
''')
        dst.write_bytes(text.encode())
        rows.append(dict(source=name,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            target=str(dst.relative_to(ROOT)),target_sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
    out=ROOT/'reports/input/wp1432-tool-derivation-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(rows,indent=2)+'\n').encode())
    print('WP1432_TOOLS_READY')

if __name__=='__main__': main()
