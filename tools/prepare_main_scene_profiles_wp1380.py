#!/usr/bin/env python3
"""Extend the frozen WP1379 observation tools to all saved display profiles.

The executable, private diagnostic keys and guest savedata identity remain
WP1379. WP1380 identifies host test tooling only.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    manifest = ROOT/'reports/renderer/wp1380-profile-tool-derivation.json'
    assert not manifest.exists()
    frozen = json.loads((ROOT/'reports/input/wp1379-main-scene-runtime-inputs-v1.json').read_bytes())
    for name, expected in frozen.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    rows = []

    def derive(source, destination, edits):
        before = (ROOT/source).read_bytes()
        text = before.decode().replace('\r\n', '\n')
        for old, new in edits:
            assert text.count(old) == 1, (source, old, text.count(old))
            text = text.replace(old, new)
        after = text.encode()
        target = ROOT/destination
        assert not target.exists()
        target.write_bytes(after)
        rows.append(dict(source=source, destination=destination,
            source_sha256=hashlib.sha256(before).hexdigest(),
            destination_sha256=hashlib.sha256(after).hexdigest(), replacements=edits))

    derive('tools/prepare_boot_selection_wp1379.py', 'tools/prepare_boot_selection_wp1380.py', [
        ('choices=(0, 2)', 'choices=(0, 1, 2, 3, 4)'),
        ("rewritten = rewrite_display(record, '720p60' if args.profile == 0 else 'frame-packed-720p30', 10)",
         "names = ('720p60', '1080p30', 'frame-packed-720p30',\n"
         "             'frame-sequential-720p30', 'side-by-side-1080p30')\n"
         "    rewritten = rewrite_display(record, names[args.profile], 10)")])

    display_check = """if ($DisplayProfile -eq 2) { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*configured=0x81' } else { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*size=1280x720' }""".replace('\r', r'\r').replace('\n', r'\n')
    replacement_check = """if ($DisplayProfile -eq 2) { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*configured=0x81 [^\r\n]*size=1280x1470 ' } elseif ($DisplayProfile -in @(1,4)) { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*size=1920x1080 ' } else { $tty -match 'OPENMW_PS3_VIDEO_MODE_TRANSITION schema=2 passed=1 [^\r\n]*size=1280x720 ' }""".replace('\r', r'\r').replace('\n', r'\n')
    derive('scripts/run-main-scene-clear-rpcs3-wp1379.ps1', 'scripts/run-main-scene-profiles-rpcs3-wp1380.ps1', [
        ('# WP1379: per-eye main-stage clear candidate over v2.45; established scene/input protocol.',
         '# WP1380: saved-display-profile observations of the unchanged audited WP1379 EBOOT.'),
        ('[ValidateSet(0,2)]', '[ValidateSet(0,1,2,3,4)]'),
        ('tools/prepare_boot_selection_wp1379.py', 'tools/prepare_boot_selection_wp1380.py'),
        (display_check, replacement_check),
        ("'wp1379-main-scene-clear-result.json'", "'wp1380-main-scene-profiles-result.json'"),
        ("work_package='WP-1379-MAIN-SCENE-CLEAR'", "work_package='WP-1380-MAIN-SCENE-PROFILES'")])

    derive('tools/assess_main_scene_clear_wp1379.py', 'tools/assess_main_scene_profiles_wp1380.py', [
        ('wp1379-main-scene-clear-result.json', 'wp1380-main-scene-profiles-result.json'),
        ('scripts/run-main-scene-clear-rpcs3-wp1379.ps1', 'scripts/run-main-scene-profiles-rpcs3-wp1380.ps1'),
        ('assert profile in (0,2)', 'assert profile in (0,1,2,3,4)'),
        ("    helper = read('vgamepad.out'); read('vgamepad.err')", """    targets = records(tty, 'OPENMW_PS3_STEREO_TARGETS')
    expected_surface = {0:'1280x720', 1:'1920x1080', 2:'1280x1470', 3:'1280x720', 4:'1920x1080'}[profile]
    expected_logical = '1920x1080' if profile in (1,4) else '1280x720'
    expected_eye = '960x1080' if profile == 4 else '1280x720'
    target_ok = not targets if profile < 2 else bool(targets) and all(
        r['profile'] == str(profile) and r['mode'] == str(profile-1)
        and r['surface'] == expected_surface and r['logical'] == expected_logical
        and r['eye'] == expected_eye and r['targets'] == '2' and r['depth_step'] == '10'
        for r in targets)
    helper = read('vgamepad.out'); read('vgamepad.err')"""),
        ("    work = records(tty,'OPENMW_PS3_WP1336_RENDER_WORK')", """    dimensions_ok = bool(images) and all(
        f"{r['width']}x{r['height']}" == expected_surface for r in images)
    work = records(tty,'OPENMW_PS3_WP1336_RENDER_WORK')"""),
        ("work_package='WP-1379-MAIN-SCENE'", "work_package='WP-1380-MAIN-SCENE-PROFILES'"),
        ('elapsed_seconds=base[\'elapsed_seconds\'],commands=commands,images=images,',
         "elapsed_seconds=base['elapsed_seconds'],commands=commands,images=images,\n"
         "        stereo_targets=targets,stereo_targets_match_profile=target_ok,\n"
         "        native_capture_dimensions_match_profile=dimensions_ok,\n"
         "        sequential_eye_alternation_visually_verified=False,")])
    manifest.write_bytes((json.dumps(dict(derivations=rows, executable_changed=False,
        runtime_tested=False), indent=2)+'\n').encode())
    print('WP1380_PROFILE_TOOLS_PREPARED files='+str(len(rows)))


if __name__ == '__main__': main()
