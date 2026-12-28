"""Review CLOSED WP1390; keep its failed runtime gate and save intact."""
import hashlib
import io
import json
from pathlib import Path
import re
import struct

from PIL import Image
from assess_tutorial_recovery_wp1387 import save_summary

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/runtime/wp1390-full-route-0001'
RUNTIME = ROOT/'artifacts/diagnostics/wp1390-full-route-live-0001'
PAYLOAD = ROOT/'artifacts/diagnostics/wp1389-reload-candidate-payload-v1'
CHECKED = {}


def watch(path, expected=None):
    path = Path(path).resolve(strict=True)
    raw = path.read_bytes()
    value = hashlib.sha256(raw).hexdigest()
    assert expected is None or value == expected, str(path)
    CHECKED[str(path)] = value
    return raw


def obj(path):
    return json.loads(watch(path))


def screenshot(data):
    offset = 0
    found = []
    while offset < len(data):
        assert offset + 16 <= len(data)
        tag, size, _, _ = struct.unpack_from('<4sIII', data, offset)
        end = offset + 16 + size
        assert end <= len(data)
        if tag == b'SAVE':
            cursor = offset + 16
            while cursor < end:
                assert cursor + 8 <= end
                name, length = struct.unpack_from('<4sI', data, cursor)
                assert cursor + 8 + length <= end
                if name == b'SCRN':
                    found.append(data[cursor+8:cursor+8+length])
                cursor += 8 + length
        offset = end
    assert len(found) == 1
    with Image.open(io.BytesIO(found[0])) as image:
        assert image.format == 'JPEG'
        image.load()
        assert image.size == (1280, 658)
        assert image.getextrema() == ((0, 0), (0, 0), (0, 0))
        return dict(jpeg_bytes=len(found[0]), width=image.width, height=image.height,
            all_pixels_black=True, argb_staging_bytes=image.width*image.height*4,
            decoded_rgb_bytes=image.width*image.height*3,
            jpeg_sha256=hashlib.sha256(found[0]).hexdigest())


def main():
    frozen = obj(ROOT/'reports/input/wp1390-full-route-inputs-v1.json')
    assert len(frozen) == 20
    for path, expected in frozen.items():
        watch(path, expected)
    derivation = obj(ROOT/'reports/input/wp1390-full-route-tool-derivation.json')
    assert len(derivation['derivations']) == 3
    for row in derivation['derivations']:
        text = watch(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == watch(ROOT/row['output'], row['output_sha256'])
    for local, source in [('executed-runner.ps1', 'scripts/run-full-route-rpcs3-wp1390.ps1'),
            ('executed-base-runner.ps1', 'scripts/run-native-session-rpcs3-wp1390.ps1'),
            ('executed-helper.py', 'scripts/wp1390-vgamepad-ui.py')]:
        watch(EVIDENCE/local, CHECKED[str(ROOT/source)])
    base = obj(EVIDENCE/'result.json')
    original = obj(EVIDENCE/'wp1390-full-route-result.json')
    host = obj(EVIDENCE/'host-runtime-pid.json')
    assert not base['passed'] and not original['passed']
    assert original['base_runner_exit_code'] == 1 and len(original['checks']) == 58
    assert base['session_ready'] and base['session_finished']
    assert base['session_contract'] == 'ordinary-native-single-player-or-tes3mp'
    assert not base['timed_out'] and not base['process_alive_after_grace']
    assert not base['host_observation_completed'] and not base['live_guest_log_reads']
    audit = obj(EVIDENCE/'post-run-payload-audit.json')
    assert audit['passed'] and audit['selected_rpcs3_stopped']
    assert len(audit['payloads']) == 398 and len(audit['owner_files']) == 6
    for row in audit['payloads']:
        assert row['passed']
        watch(PAYLOAD/'stage'/row['path'], row['package_sha256'])
        watch(RUNTIME/'stage'/row['path'], row['runtime_sha256'])
    for row in audit['owner_files']:
        assert row['passed']
        watch(ROOT.parent/'Morrowind/Data Files'/row['path'], row['actual_sha256'])
    restoration = ['owner_files_preserved', 'hardware_manifest_preserved',
        'main_config_restored', 'existing_pregame_input_preserved',
        'temporary_input_profile_removed', 'installed_title_junction_removed',
        'input_profiles_restored', 'selection_profile_removed', 'legacy_files_preserved',
        'capture_key_preserved', 'capture_files_restored', 'diagnostic_markers_restored']
    assert all(original['checks'][key] for key in restoration)
    tty = watch(EVIDENCE/'TTY.log').decode(errors='replace')
    lines = tty.splitlines()
    markers = [
        'phase=focus_seed name=newgame',
        'stage=new_game_complete',
        'phase=layout state=2 chargen=-1 saving_allowed=1',
        'phase=click name=savegame',
        'SAVE_SCREENSHOT_POLICY schema=1 result=0 available=8495104 reserve=8388608 skip=0',
        'LEGACY_GL_REJECT op=glReadPixels reason=native_readback_path_required',
        "'Day 2 - 17 Last Seed 2 p.m.' is saved in",
        'phase=click name=loadgame',
        'phase=dialog_ready saving=0',
        'UI_STAGING_OOM kind=texture width=1280 height=658',
        'Fatal error: MyGUI EXCEPTION : Native UI packet rejected with status 7 backend reason 0']
    ordered = []
    cursor = 0
    for marker in markers:
        matches = [(n, line) for n, line in enumerate(lines, 1) if n > cursor and marker in line]
        assert matches, marker
        cursor, text = matches[0]
        ordered.append(dict(line=cursor, text=text))
    assert tty.count('stage=new_game_complete') == 1
    assert tty.count('phase=click name=savegame') == tty.count('phase=click name=loadgame') == 1
    assert 'Reading save file' not in tty and 'phase=load_dispatch' not in tty
    assert 'WP1388_SCENE_CLEAR_RECLAIM' not in tty
    assert 'CHARGEN_COMPLETION_ACTION' not in tty
    commands = sorted((EVIDENCE/'commands').glob('[0-9][0-9][0-9][0-9].json'))
    assert len(commands) == 150
    for sequence, path in enumerate(commands, 1):
        command = obj(path)
        receipt = obj(path.with_name(path.stem+'.done.json'))
        assert command['sequence'] == receipt['sequence'] == sequence
        assert receipt['command_sha256'] == CHECKED[str(path)]
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert command['kind'] in ('button', 'axes')
    assert command['kind'] == 'button' and command['button'] == 'a'
    helper = watch(EVIDENCE/'vgamepad.out').decode()
    assert helper.count('WP1390_COMMAND_DONE ') == 150
    assert 'WP1390_VGAMEPAD_DONE bootstrap=0 commands=150 captured=0 finished=0' in helper
    assert watch(EVIDENCE/'vgamepad.err') == b''
    captures = sorted(EVIDENCE.glob('host-[0-9][0-9][0-9][0-9].json'))
    assert len(captures) == 161
    for path in captures:
        capture = obj(path)
        assert capture['pid'] == host['pid'] == 13904
        assert capture['host_identity_sha256'] == CHECKED[str(EVIDENCE/'host-runtime-pid.json')]
        assert not capture['guest_log_read'] and not capture['guest_memory_read']
        assert not capture['native_framebuffer_proof']
        watch(path.with_suffix('.png'), capture['png_sha256'])
    assert not (EVIDENCE/'host-0162.png').exists()
    visuals = obj(ROOT/'reports/input/wp1390-visual-observations-v1.json')
    assert set(visuals['observations']) <= {p.with_suffix('.png').name for p in captures}
    saves = list((RUNTIME/'stage/USRDIR/userdata/openmw/saves').rglob('*.omwsave'))
    assert len(saves) == 1
    data = watch(saves[0], '53be9edf8451e1765dcc0d39a6695bfb0d070cda53247b94e9327abcc32ec10f')
    saved = save_summary(data)
    saved['path'] = str(saves[0])
    saved['sha256'] = CHECKED[str(saves[0])]
    saved['screenshot'] = screenshot(data)
    assert saved['bytes'] == 104630 and saved['metadata']['screenshot_bytes'] == 14069
    progress = [line for line in lines if 'OPENMW_PS3_NEW_GAME_PROGRESS schema=' in line]
    assert len(progress) == 40
    assert progress == watch(EVIDENCE/'openmw_ps3_w1375_new_game_trace.txt').decode().splitlines()
    for path in EVIDENCE.rglob('*'):
        if path.is_file() and str(path.resolve()) not in CHECKED:
            watch(path)
    for path in [__file__, ROOT/'tools/assess_tutorial_recovery_wp1387.py',
            ROOT/'tools/assess_tutorial_observation_wp1387.py']:
        watch(path)
    failed = [key for key, value in original['checks'].items() if not value]
    report = dict(work_package='WP-1390', evidence_integrity_passed=True,
        original_run_passed=False, original_failed_checks=failed,
        original_check_count=58, original_passed_checks=58-len(failed),
        original_results_rewritten=False, frozen_inputs_verified=20,
        derived_tools_reconstructed=3, runtime_state='closed',
        elapsed_seconds=base['elapsed_seconds'], restoration_checks_passed=restoration,
        completed_commands=150, owned_window_captures=161,
        ordinary_chargen_visually_complete=True, saved_game_structurally_valid=True,
        ordinary_reload_completed=False, ordered_failure_evidence=ordered,
        save=saved, visuals=visuals,
        diagnostic_conclusion='Load dialog UI staging allocation failed before any save reload dispatch. Saved JPEG is black 1280x658 and matches the failing texture dimensions.',
        limitations=[
            'Screenshot identity is inferred from matching dimensions, dialog path and source; the OOM marker lacks a texture identity.',
            'requested_bytes and capacity_bytes print as literal zu; exact allocator request/capacity was not captured. ARGB byte count is computed from dimensions.',
            'Kernel-free memory readings do not measure libc free heap or its largest contiguous allocation.',
            'Original no_save_or_load_exception passes only a narrow textual predicate and does not negate the fatal UI exception.',
            'The empty-world New Game cleanup does not call Scene::clear; populated cleanup was not exercised because reload never started.',
            'The reused payload identity mentions a WP1387 save fixture, but this runner starts with an empty save directory and imports no save.',
            'No final native framebuffer capture, hardware, stereo, FPS or complete-world validation.'],
        physical_ps3_evidence=False, hardware_freeze_resolved=False,
        hardware_package_promoted=False, full_goal_complete=False,
        checked_files_sha256=CHECKED)
    output = ROOT/'reports/input/wp1390-full-route-review-v1.json'
    assert not output.exists(), 'Preserve prior review; use a new output version'
    output.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(json.dumps({key: report[key] for key in ('evidence_integrity_passed',
        'original_passed_checks', 'original_check_count', 'original_failed_checks',
        'diagnostic_conclusion')}, indent=2))
    print('WP1390_CLOSED_REVIEW_PASS rehashed='+str(len(CHECKED))+' runtime_gate=FAILED_preserved')


if __name__ == '__main__':
    main()
