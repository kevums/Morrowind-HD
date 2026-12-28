"""Record the exact adaptations of the retained native build and audit tools."""
import json

from prepare_menu_focus_wp1400 import ROOT, digest


def main():
    rows = []
    common = [('1398', '1400'), ('save_preview_lifetime', 'menu_focus'),
              ('save-preview-lifetime', 'menu-focus')]

    def derive(source, destination, changes):
        original = ROOT / source
        text = original.read_text()
        applied = []
        for old, new in changes:
            count = text.count(old)
            if not count and (old, new) in common:
                continue
            assert count, (source, old)
            text = text.replace(old, new)
            applied.append(dict(old=old, new=new, count=count))
        target = ROOT / destination
        if target.exists():
            assert target.read_bytes() == text.encode(), str(target)
        else:
            target.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(original), output=destination,
                         output_sha256=digest(target), changes=applied))

    derive('tools/control_save_preview_lifetime_wp1398.py', 'tools/control_menu_focus_wp1400.py', common + [
        ('Reproduce retained capture and save consumers before changing admission lifetimes.',
         'Reproduce the retained native menu consumer before changing focus selection.'),
        ('assert len(units) == 2', 'assert len(units) == 1'),
        ('count=2 restored=1', 'count=1 restored=1')])
    derive('tools/compile_save_preview_lifetime_wp1398.py', 'tools/compile_menu_focus_wp1400.py', common + [
        ('Compile capture and encoding consumers with exact retained controls.',
         'Compile the menu focus correction with its exact retained control.'),
        ('wp1400-menu-focus-host-v3', 'wp1400-menu-focus-host-v1'),
        ("'actual_capture_and_write_bodies_tested',\n        'real_osg_jpeg_writer','candidate_capture_without_existing_tile'",
         "'actual_controller_handler_tested',\n        'control_restored_focus_mismatch_reproduced','candidate_restored_focus_navigation_correct','class_layout_unchanged'"),
        ('assert len(selected)==2', 'assert len(selected)==1'),
        ("    helper=watch(ROOT/'platform/ps3/renderer/SavePreviewMemory.hpp')\n", ''),
        ('rebuilt_game_objects=2,retained_game_objects=43', 'rebuilt_game_objects=1,retained_game_objects=44'),
        ("            previous=control['objects'][u['target']]['dependency_sha256']\n",
         "            previous=control['objects'][u['target']]['dependency_sha256']\n"
         "            assert deps==set(previous), 'Menu focus must not change the dependency set'\n"),
        ("                else:\n                    assert p==str(helper) or not p.startswith((str(ROOT)+'/',str(SOURCE)+'/')),p\n                    watch(p,h)\n", ''),
        ('consumers=2 restored=1', 'consumers=1 restored=1')])
    derive('tools/build_save_preview_lifetime_wp1398.py', 'tools/build_menu_focus_wp1400.py', common + [
        ('Link the save-preview lifetime correction', 'Link the menu focus correction'),
        ('assert len(targets) == 2', 'assert len(targets) == 1'),
        ('rebuilt=2 retained=43', 'rebuilt=1 retained=44')])
    derive('tools/audit_save_preview_lifetime_wp1398.py', 'tools/audit_menu_focus_wp1400.py', common + [
        ('Audit both preview consumers and preserve the corrected PNG and retained PS3 link.',
         'Audit the menu focus consumer and preserve all retained PS3 rendering and save fixes.'),
        ('==(2,43)', '==(1,44)'),
        ("'candidate_capture_without_existing_tile',\n        'actual_capture_and_write_bodies_tested','real_osg_jpeg_writer'",
         "'candidate_restored_focus_navigation_correct',\n        'actual_controller_handler_tested','control_restored_focus_mismatch_reproduced','class_layout_unchanged'"),
        ("        assert pair['candidate']['removed_dependencies']==sorted(set(a)-set(b))",
         "        assert pair['candidate']['removed_dependencies']==sorted(set(a)-set(b))\n"
         "        assert set(a)==set(b), 'Menu focus must not change the dependency set'"),
        ('rebuilt_game_objects=2,retained_game_objects=43', 'rebuilt_game_objects=1,retained_game_objects=44'),
        ('candidate_capture_without_existing_tile_in_host=True', 'actual_controller_handler_host_tested=True'),
        ('encode_phase_rechecked=True', 'restored_focus_navigation_correct=True')])
    for source, destination in [
        ('scripts/link-save-preview-lifetime-wp1398.sh', 'scripts/link-menu-focus-wp1400.sh'),
        ('scripts/isolate-save-preview-lifetime-wp1398.sh', 'scripts/isolate-menu-focus-wp1400.sh'),
        ('tools/isolate_save_preview_lifetime_wp1398.py', 'tools/isolate_menu_focus_wp1400.py'),
        ('tools/verify_save_preview_lifetime_isolation_wp1398.py', 'tools/verify_menu_focus_isolation_wp1400.py')]:
        changes = [(a, b) for a, b in common if a in (ROOT/source).read_text()]
        for old, new in [('SAVE_PREVIEW_LIFETIME', 'MENU_FOCUS'), ('SAVE-PREVIEW-LIFETIME', 'MENU-FOCUS')]:
            if old in (ROOT/source).read_text():
                changes.append((old, new))
        derive(source, destination, changes)
    output = ROOT / 'reports/input/wp1400-native-tool-derivation-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1400', passed=True, derivations=rows), indent=2)+'\n').encode())
    print('WP1400_NATIVE_TOOLS_DERIVED count='+str(len(rows)), flush=True)


if __name__ == '__main__':
    main()
