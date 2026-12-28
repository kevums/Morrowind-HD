"""Derive isolated build tools from the accepted WP1433 baseline."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    names = [
        'tools/compile_exterior_heap_trace_wp1433.py',
        'tools/audit_exterior_heap_trace_wp1433.py',
        'tools/build_exterior_heap_trace_wp1433.py',
        'tools/prepare_exterior_heap_native_wp1433.py',
        'tools/check_exterior_trace_wp1433.py',
        'tools/audit_exterior_heap_isolation_wp1433.py',
        'tools/package_exterior_heap_wp1433.py',
        'tools/audit_exterior_heap_package_wp1433.py',
        'tools/prepare_exterior_heap_selection_wp1433.py',
        'scripts/link-exterior-heap-wp1433.sh',
        'scripts/finish-exterior-heap-native-wp1433.sh',
        'scripts/package-exterior-heap-wp1433.sh',
        'scripts/run-exterior-budget-rpcs3-wp1433.ps1',
        'scripts/invoke-exterior-budget-wp1433.ps1',
        'config/param-openmw-wp1433-exterior-heap.xml',
    ]
    for name in names:
        target = ROOT/name.replace('1433', '1434')
        assert not target.exists(), target
        text = (ROOT/name).read_text().replace('1433', '1434').replace('2.63', '2.64')
        if name.endswith('compile_exterior_heap_trace_wp1433.py'):
            text = text.replace("endswith('/ExteriorHeapBudget.hpp')", "endswith('/ExteriorStreamingPolicy.hpp')")
        if name.endswith('build_exterior_heap_trace_wp1433.py'):
            text = text.replace('pressure_batch=1)', 'pressure_batch=4, update_seconds=0.05, batch_microseconds=3000)')
        if name.endswith('prepare_exterior_heap_native_wp1433.py'):
            text = text.replace("BASE.parent/'openmw-wp1430-v1-raw.elf'", "BASE.parent/'openmw-wp1433-v1-raw.elf'")
        if name.endswith('package_exterior_heap_wp1433.py'):
            text = text.replace('discounted reusable heap accounting for persistent exterior streaming',
                'bounded nearest-first replacement and faster exterior streaming')
        if name.endswith('run-exterior-budget-rpcs3-wp1433.ps1'):
            # The user's private immutable fixture is reused, never packaged.
            text = text.replace('wp1434-owner-door-save-v1', 'wp1433-owner-door-save-v1')
        target.write_bytes(text.encode())
    print('WP1434_TOOLS_DERIVED')

if __name__ == '__main__': main()
