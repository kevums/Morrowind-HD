"""Derive packaging checks with evidence scoped to the corrected controller image."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    sources,outputs,changes = {},{},[]
    for stem in ['package','audit']:
        source = f'tools/{stem}_main_scene_hardware_wp1381.py'
        target = ROOT/f'tools/{stem}_controller_hardware_wp1385.py'
        before = (ROOT/source).read_bytes()
        sources[source] = hashlib.sha256(before).hexdigest()
        text = before.decode().replace('\r\n','\n')
        def change(old,new,count=1):
            nonlocal text
            assert text.count(old) == count,(source,old,text.count(old),count)
            text = text.replace(old,new)
            changes.append(dict(source=source,old=old,new=new,count=count))
        start = text.index('    # All display observations')
        end = text.index("    assert identity['version']",start)
        old = text[start:end]
        new = """    # This executable changes one controller unit. WP1384 supplies a matched
    # mono menu comparison; prior stereo observations used a different image.
    comparison_path = ROOT/'reports/input/wp1384-controller-comparison-v1.json'
    assert digest(comparison_path) == 'e4d660d2b9363a71e669059ca972dc8471b28cee1ae6f14d663db3915af30061'
    comparison = json.loads(comparison_path.read_bytes())
    assert comparison['passed'] and comparison['candidate_post_menu_camera_stable']
    assert comparison['candidate_inventory_open_selection_and_return_observed']
    for name,value in comparison['checked_files_sha256'].items():
        relative = Path(name.replace('\\\\','/'))
        assert not relative.is_absolute() and '..' not in relative.parts
        assert digest(ROOT/relative) == value
"""
        if stem == 'audit':
            new += "    check(comparison_path)\n    for name,value in comparison['checked_files_sha256'].items(): check(ROOT/name.replace('\\\\','/'),value)\n"
        change(old,new)
        # Counts are stored for reproducibility; each template is pinned above.
        for old,new in [('1381','1385'),('02.46','02.47'),('v2.46','v2.47'),
            ('main-scene-clear','controller-release'),('main-scene-hardware-v1','controller-hardware-v1'),
            ('main_scene_hardware','controller_hardware'),('assess_main_scene_new_game','assess_controller_new_game'),
            ('run-main-scene-new-game','run-controller-new-game'),
            ('param-openmw-wp1385-main-scene.xml','param-openmw-wp1385-controller.xml'),
            ('wp1379-main-scene-native-audit-v1.json','wp1383-controller-release-native-audit-v1.json'),
            ('wp1379-main-scene-isolation-recheck-v1.json','wp1383-controller-release-isolation-v1.json'),
            ('wp1379-main-scene-nativepack-v1','wp1383-controller-release-nativepack-v1'),
            ('OPENMWPS3-W1379','OPENMWPS3-W1383'),('.w1379of','.w1383of'),
            ('controlled_game_objects=42,rebuilt_game_objects=3,retained_game_objects=39',
             'controlled_game_objects=43,rebuilt_game_objects=1,retained_game_objects=42'),
            ("native['rebuilt_game_objects'] == 3 and native['retained_game_objects'] == 39",
             "native['rebuilt_game_objects'] == 1 and native['retained_game_objects'] == 42"),
            ('tools/verify_main_scene_isolation_wp1379.py','tools/verify_controller_isolation_wp1383.py'),
            ('tools/prepare_boot_selection_wp1379.py','tools/prepare_boot_selection_wp1383.py'),
            ('tools/derive_main_scene_new_game_wp1385.py','tools/derive_controller_new_game_wp1385.py'),
            ('The same executable passed the previous four display observations.',
             'The same executable passed the WP1384 mono controller comparison; stereo was not retested on this image.'),
            ('stereo_retested_on_this_image=True','stereo_retested_on_this_image=False')]:
            if old in text:
                change(old,new,text.count(old))
        assert not target.exists()
        target.write_bytes(text.encode())
        outputs[str(target.relative_to(ROOT))] = hashlib.sha256(target.read_bytes()).hexdigest()
    report = ROOT/'reports/input/wp1385-package-tool-derivation.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(sources_sha256=sources,outputs_sha256=outputs,replacements=changes),indent=2)+'\n').encode())
    print('WP1385_PACKAGE_DERIVATION_PASS outputs=2')


if __name__ == '__main__':
    main()
