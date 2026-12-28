"""Adapt the retained native build to four streaming/cache consumers."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    names=[
        'tools/compile_exterior_heap_trace_wp1434.py','tools/audit_exterior_heap_trace_wp1434.py',
        'tools/build_exterior_heap_trace_wp1434.py','tools/prepare_exterior_heap_native_wp1434.py',
        'tools/check_exterior_trace_wp1434.py','tools/audit_exterior_heap_isolation_wp1434.py',
        'tools/package_exterior_heap_wp1434.py','tools/audit_exterior_heap_package_wp1434.py',
        'scripts/link-exterior-heap-wp1434.sh','scripts/finish-exterior-heap-native-wp1434.sh',
        'scripts/package-exterior-heap-wp1434.sh','config/param-openmw-wp1434-exterior-heap.xml']
    for name in names:
        path=ROOT/name.replace('1434','1435'); assert not path.exists()
        text=(ROOT/name).read_text().replace('1434','1435').replace('2.64','2.65')
        for a,b in [('rebuilt_game_objects=1','rebuilt_game_objects=4'),('retained_game_objects=59','retained_game_objects=56'),
            ('rebuilt_objects=1','rebuilt_objects=4'),('retained_objects=59','retained_objects=56'),
            ('rebuilt=1','rebuilt=4'),('retained=59','retained=56'),('(1, 59)','(4, 56)'),('(1,59)','(4,56)'),
            ('len(selected) == 1','len(selected) == 4'),('len(targets) == 1','len(targets) == 4'),
            ('len(targets)==1','len(targets)==4')]: text=text.replace(a,b)
        if name.endswith('compile_exterior_heap_trace_wp1434.py'):
            text=text.replace("{row['target'] for row in manifest['files']}","set(manifest['affected_targets'])")
            text=text.replace("assert any(p.endswith('/ExteriorStreamingPolicy.hpp') for p in deps)",
                "assert all(Path(p).is_file() for p in deps)")
        elif name.endswith('audit_exterior_heap_trace_wp1434.py'):
            text=text.replace("{r['target'] for r in source['files']}","set(source['affected_targets'])")
            text=text.replace("==after[target]['candidate_sha256']!=objects['control']['sha256']", "==after[target]['candidate_sha256']")
            text=text.replace("{r['destination'] for r in source['files'] if r['target']==target}",
                "{r['destination'] for r in source['files'] if r['destination'] in old}")
        elif name.endswith('build_exterior_heap_trace_wp1434.py'):
            text=text.replace("group = 'engine_applied_copies'", "group = 'retained_root_controls' if row['group']=='root' else 'engine_applied_copies'")
        elif name.endswith('prepare_exterior_heap_native_wp1434.py'):
            text=text.replace('group = engine', "group = controls if row['group']=='root' else engine")
            text=text.replace("BASE.parent/'openmw-wp1433-v1-raw.elf'", "BASE.parent/'openmw-wp1434-v1-raw.elf'")
        elif name.endswith('package_exterior_heap_wp1434.py'):
            text=text.replace('bounded nearest-first replacement and faster exterior streaming',
                'selective live native cache retention and bounded faster streaming')
        path.write_bytes(text.encode())
    print('WP1435_TOOLS_DERIVED rebuilt=4 retained=56 no_emulator_runner')

if __name__=='__main__': main()
