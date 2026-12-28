"""Retain WP1435 and fix the completed-work movement anchor in one scene unit."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    names = [
        'tools/compile_exterior_heap_trace_wp1434.py', 'tools/audit_exterior_heap_trace_wp1434.py',
        'tools/build_exterior_heap_trace_wp1434.py', 'tools/prepare_exterior_heap_native_wp1434.py',
        'tools/check_exterior_trace_wp1434.py', 'tools/audit_exterior_heap_isolation_wp1434.py',
        'tools/package_exterior_heap_wp1434.py', 'tools/audit_exterior_heap_package_wp1434.py',
        'scripts/link-exterior-heap-wp1434.sh', 'scripts/finish-exterior-heap-native-wp1434.sh',
        'scripts/package-exterior-heap-wp1434.sh', 'config/param-openmw-wp1434-exterior-heap.xml']
    for name in names:
        path = ROOT / name.replace('1434', '1436')
        assert not path.exists()
        text = (ROOT / name).read_text().replace('1434', '1436').replace('2.64', '2.66')
        text = text.replace("BASE.parent/'openmw-wp1433-v1-raw.elf'", "BASE.parent/'openmw-wp1435-v1-raw.elf'")
        text = text.replace('bounded nearest-first replacement and faster exterior streaming',
                            'persistent streaming, live cache retention and corrected idle wake')
        path.write_bytes(text.encode())
    original = (ROOT / 'tools/prepare_exterior_heap_wp1434.py').read_text()
    start, end = original.index('def transform(text):'), original.index('\ndef main():')
    transform = '''def transform(text):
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

'''
    text = original[:start] + transform + original[end:]
    text = text.replace('wp1433-exterior-heap', 'wp1435-exterior-heap')
    text = text.replace('e04dab78fd0c499d524f7c162abf3c572d8e6e26490fe6e1ce629e9fe14f74a8',
                        'f9b7877edfa1862c9d2e06b18eec287801f9f52286b99d026958a369b43ebd81')
    # The trace transform above intentionally names the preceding WP1435 path.
    text = text.replace('1434', '1436').replace('ExteriorStreamingPolicy.hpp', 'ExteriorStreamingWork.hpp')
    text = text.replace('wp1436-ps3-exterior-streaming.patch', 'wp1436-ps3-streaming-idle-wake.patch')
    path = ROOT / 'tools/prepare_exterior_heap_wp1436.py'
    assert not path.exists()
    path.write_bytes(text.encode())
    print('WP1436_TOOLS_DERIVED rebuilt=1 retained=59 no_emulator_runner')


if __name__ == '__main__':
    main()
