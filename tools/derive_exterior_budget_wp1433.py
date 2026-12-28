"""Derive one-unit build tools without rewriting retained WP1432 evidence."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    names = [
        'tools/prepare_exterior_heap_wp1432.py',
        'tools/compile_exterior_heap_trace_wp1432.py',
        'tools/audit_exterior_heap_trace_wp1432.py',
        'tools/build_exterior_heap_trace_wp1432.py',
        'tools/prepare_exterior_heap_native_wp1432.py',
        'tools/check_exterior_trace_wp1432.py',
        'tools/audit_exterior_heap_isolation_wp1432.py',
        'scripts/link-exterior-heap-wp1432.sh',
        'scripts/finish-exterior-heap-native-wp1432.sh',
    ]
    for name in names:
        target = ROOT/name.replace('1432', '1433')
        assert not target.exists()
        text = (ROOT/name).read_text().replace('1432', '1433')
        text = text.replace('ExteriorHeapSegments.hpp', 'ExteriorHeapBudget.hpp')
        if name.endswith('prepare_exterior_heap_wp1432.py'):
            text = text.replace('Bounded reuse of existing malloc capacity for ongoing near-object admission.',
                'Conservative nonallocating heap accounting for near-object admission.')
            text = text.replace('        void* allocate(std::size_t bytes) const { return std::malloc(bytes); }\n        void release(void* memory) const { std::free(memory); }\n', '')
            text = text.replace('ExteriorHeapReserve<Ps3ExteriorHeapBackend> heapReserve',
                'ExteriorHeapBudget<Ps3ExteriorHeapBackend> heapBudget')
            text = text.replace('heapReserve', 'heapBudget')
            text = text.replace('HEAP_REJECT', 'BUDGET_REJECT').replace('HEAP_ADMISSION', 'BUDGET_ADMISSION')
            text = text.replace('// Keep pressure batches shorter while retaining the actual reserve\n            // until every insertion and diagnostic in this update has finished.',
                '// Resample after each actual object under memory pressure.')
            text = text.replace('heapBudget.held() && activated >= heapBudget.PressureBatch',
                'heapAdmitted != 0 && activated >= heapBudget.PressureBatch')
            text = text.replace('"heap_reserved"', '"heap_budget"')
            text = text.replace('guard_bytes=%u kernel_minimum=%u held=%u batch_limit=%u',
                'heap_credit=%u kernel_minimum=%u batch_limit=%u')
            text = text.replace('heapBudget.bytesHeld()', 'heapBudget.creditBytes()')
            text = text.replace('heapBudget.held() ? 1U : 0U, heapBudget.PressureBatch', 'heapBudget.PressureBatch')
            text = text.replace('contiguous_heap_reserve=2097152',
                'heap_credit_maximum=4194304, heap_credit_divisor=2, pressure_batch=1, probe_allocations=False')
        elif name.endswith('compile_exterior_heap_trace_wp1432.py'):
            text = text.replace('held_heap_reserve=2097152', 'heap_credit_maximum=4194304, probe_allocations=False')
        elif name.endswith('build_exterior_heap_trace_wp1432.py'):
            text = text.replace('heap_segment_bytes=65536, held_heap_reserve_minimum=2097152,',
                'probe_allocations=False, heap_credit_divisor=2,')
            text = text.replace('held_heap_reserve_maximum=4194304', 'heap_credit_maximum=4194304')
            text = text.replace('kernel_plus_held_reserve_minimum=8388608, single_contiguous_guard=False',
                'discounted_combined_budget_minimum=8388608, pressure_batch=1')
        target.write_bytes(text.encode())
    summary = ROOT/'tools/summarize_exterior_transitions_wp1433.py'
    assert not summary.exists()
    summary.write_bytes((ROOT/'tools/summarize_exterior_transitions_wp1431.py').read_text()
        .replace("choices=['1430', '1431']", "choices=['1430', '1431', '1432', '1433']")
        .replace("r['stage']=='heap_reserved'", "r['stage'] in {'heap_reserved', 'heap_budget'}").encode())
    print('WP1433_TOOLS_DERIVED parent=1430 retained=59 rebuilt=1')

if __name__ == '__main__': main()
