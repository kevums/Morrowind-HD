"""Review CLOSED WP1394; preserve failed capture gates and expanded-route counts."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image

from assess_save_preview_runtime_wp1393 import fields, rows

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/runtime/wp1394-interior-preview-0001'
RUNTIME = ROOT/'artifacts/diagnostics/wp1394-interior-preview-live-0001'
PAYLOAD = ROOT/'artifacts/diagnostics/wp1393-save-preview-payload-v1'
CHECKED = {}


def watch(path, expected=None):
    path = Path(path).resolve(strict=True)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert expected is None or digest == expected, str(path)
    CHECKED[str(path)] = digest
    return raw


def obj(path):
    return json.loads(watch(path))


def save_info(raw, expected_cell):
    """Bounded ESM3 walk; optional SCRN and an explicitly expected cell."""
    offset, counts, metadata, chargen, screenshot = 0, Counter(), None, None, b''
    while offset < len(raw):
        assert offset + 16 <= len(raw)
        tag, size, _, _ = struct.unpack_from('<4sIII', raw, offset)
        end = offset + 16 + size
        assert end <= len(raw)
        counts[tag.decode('ascii')] += 1
        if tag in (b'SAVE', b'GLOB'):
            cursor, subs = offset + 16, []
            while cursor < end:
                assert cursor + 8 <= end
                name, length = struct.unpack_from('<4sI', raw, cursor)
                assert cursor + 8 + length <= end
                subs.append((name, raw[cursor+8:cursor+8+length]))
                cursor += 8 + length
            values = dict(subs)
            if tag == b'SAVE':
                assert metadata is None and sum(k == b'SCRN' for k, _ in subs) <= 1
                screenshot = values.get(b'SCRN', b'')
                metadata = dict(name=values[b'PLNA'].rstrip(b'\0').decode(),
                    level=struct.unpack('<i', values[b'PLLE'])[0],
                    cell=values[b'PLCE'].rstrip(b'\0').decode(),
                    description=values[b'DESC'].rstrip(b'\0').decode(),
                    dependencies=[v.rstrip(b'\0').decode() for k, v in subs if k == b'DEPE'],
                    screenshot_subrecord_present=b'SCRN' in values)
            if tag == b'GLOB' and values.get(b'NAME') == b'\x02CharGenState':
                assert chargen is None and values[b'FNAM'] == b'f'
                chargen = struct.unpack('<f', values[b'FLTV'])[0]
        offset = end
    assert counts['TES3'] == counts['SAVE'] == counts['PLAY'] == 1
    assert metadata['name'] == '1' and metadata['level'] == 1 and metadata['cell'] == expected_cell
    assert {'Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm'} <= set(metadata['dependencies'])
    assert counts['JOUR'] > 0 and counts['QUES'] > 0 and chargen == -1
    preview = dict(present=bool(screenshot), bytes=len(screenshot))
    if screenshot:
        with Image.open(io.BytesIO(screenshot)) as image:
            assert image.format == 'JPEG'
            image.load()
            preview.update(width=image.width, height=image.height,
                all_pixels_black=image.convert('RGB').getextrema() == ((0, 0),)*3,
                jpeg_sha256=hashlib.sha256(screenshot).hexdigest())
    return dict(bytes=len(raw), metadata=metadata, screenshot=preview,
                record_counts=counts, chargen_state=chargen)


def main():
    closure = obj(EVIDENCE/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert closure['guest_logs_read_only_after_exit'] and closure['shared_release_notified']
    assert closure['unified_exec_exit_code'] == 1 and not closure['lock_deleted']
    frozen = obj(ROOT/'reports/input/wp1394-interior-preview-inputs-v1.json')
    assert len(frozen) == 21
    for path, digest in frozen.items():
        watch(path, digest)
    derivation = obj(ROOT/'reports/input/wp1394-interior-preview-tool-derivation-v1.json')
    assert len(derivation['derivations']) == 2
    for row in derivation['derivations']:
        text = watch(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == watch(ROOT/row['output'], row['output_sha256'])
    for copy, source in (
            ('executed-runner.ps1', 'scripts/run-interior-preview-rpcs3-wp1394.ps1'),
            ('executed-base-runner.ps1', 'scripts/run-native-session-rpcs3-wp1390.ps1'),
            ('executed-helper.py', 'scripts/wp1394-vgamepad-ui.py')):
        watch(EVIDENCE/copy, CHECKED[str(ROOT/source)])
    base = obj(EVIDENCE/'result.json')
    original = obj(EVIDENCE/'wp1394-interior-preview-result.json')
    failed = [k for k, v in original['checks'].items() if not v]
    count_failures = ['two_ordinary_save_loads', 'two_save_headers_read', 'ordinary_save_menu',
                      'ordinary_save_completed', 'two_save_files']
    capture_failures = ['native_save_capture_admitted', 'native_save_image_captured', 'new_preview_decoded']
    assert failed == count_failures + capture_failures and not original['passed']
    assert len(original['checks']) == 62 and original['base_runner_exit_code'] == 0 and base['passed']
    assert base['session_contract'] == 'ordinary-native-single-player-or-tes3mp'
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    assert not base['timed_out'] and base['process_alive_after_grace']
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    identity = obj(EVIDENCE/'hardware-stage-identity.json')
    native, boot = obj(EVIDENCE/'native-audit.json'), obj(EVIDENCE/'boot-isolation.json')
    assert native['verification_passed']
    assert native['native_identity_sha256'] == boot['native_identity_sha256'] == identity['native_identity_sha256']
    assert base['eboot_sha256'] == original['eboot_sha256'] == identity['eboot_sha256']
    assert identity['diagnostic_only'] and identity['changed_payloads'] == ['USRDIR/EBOOT.BIN']
    assert watch(EVIDENCE/'selected-INPUTCFG')[8:12] == bytes((0, 21, 1, 64))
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
    tty = watch(EVIDENCE/'TTY.log').decode(errors='replace')
    lines = tty.splitlines()
    assert 'phase=focus_seed name=loadgame' in tty and 'phase=focus_seed name=newgame' not in tty
    for forbidden in ('LEGACY_GL_REJECT op=glReadPixels', 'UI_STAGING_OOM', 'StagingAllocationFailed',
                      'Starting a new game', 'CHARGEN_COMPLETION_ACTION', 'OPENMW_PS3_SAVE_PREVIEW_CAPTURE ',
                      'OPENMW_PS3_SAVE_PREVIEW_IMAGE '):
        assert forbidden not in tty, forbidden
    loads, headers = rows(lines, 'Reading save file '), rows(lines, 'Loading saved game ')
    assert len(loads) == len(headers) == 3
    for load, hour in zip(loads, (2, 5, 6)):
        assert f'Day_2___17_Last_Seed_{hour}_p_m_' in load['text']
    assert len(rows(lines, 'phase=click name=savegame')) == 3  # one duplicate-name attempt cancelled
    decode, memory = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_DECODE '), rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_MEMORY ')
    assert len(decode) == len(memory) == 1
    assert decode[0]['fields'] == dict(schema='1', decoded='1', width='259', height='133', bytes='14069')
    assert memory[0]['fields']['phase'] == 'decode' and memory[0]['fields']['admitted'] == '1'
    policy = rows(lines, 'OPENMW_PS3_SAVE_SCREENSHOT_POLICY ')
    assert len(policy) == 2
    for row, available in zip(policy, (4825088, 4956160)):
        assert row['fields'] == dict(schema='1', result='0', available=str(available), reserve='8388608', skip='1')
    saved = [row for row in rows(lines, 'is saved in') if "'Day 2 - 17 Last Seed " in row['text']]
    assert len(saved) == 2
    for n, hour in enumerate((5, 6)):
        assert f"'Day 2 - 17 Last Seed {hour} p.m.'" in saved[n]['text']
        assert loads[n]['line'] < policy[n]['line'] < saved[n]['line'] < loads[n+1]['line']
        assert f"Selected save file 'Day_2___17_Last_Seed_{hour}_p_m_.omwsave' has no savegame screenshot" in tty
    interior = rows(lines, 'Changing to interior')
    assert len(interior) == 3 and loads[0]['line'] < interior[0]['line'] < policy[0]['line']
    clear, reclaim = rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_MEMORY '), rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM ')
    assert len(clear) == 14 and len(reclaim) == 2
    deltas = []
    for n in range(2):
        group = clear[n*7:(n+1)*7]
        assert [r['fields']['stage'] for r in group] == ['begin', 'cells_unloaded', 'native_cache_cleared',
            'terrain_views_cleared', 'unrefs_drained', 'resource_caches_cleared', 'allocator_trimmed']
        assert group[-1]['line'] < reclaim[n]['line'] < loads[n+1]['line']
        assert reclaim[n]['fields']['readback_released'] == '0' and reclaim[n]['fields']['readback_bytes'] == '0'
        deltas.append({key: int(group[-1]['fields'][key])-int(group[0]['fields'][key])
                       for key in ('kernel_free', 'allocated', 'free', 'arena')})
    source = watch(identity['save_fixture'], identity['save_fixture_sha256'])
    saves = sorted((RUNTIME/'stage/USRDIR/userdata/openmw/saves/1').glob('*.omwsave'))
    assert len(saves) == 3 and watch(saves[0]) == source
    save_reports = []
    for n, path in enumerate(saves):
        info = save_info(watch(path), 'Seyda Neen' if n == 0 else 'Seyda Neen, Census and Excise Office')
        info.update(path=str(path), sha256=CHECKED[str(path)])
        save_reports.append(info)
    old = save_reports[0]
    assert old['bytes'] == 104630 and old['screenshot']['bytes'] == 14069
    assert (old['screenshot']['width'], old['screenshot']['height']) == (1280, 658) and old['screenshot']['all_pixels_black']
    for new in save_reports[1:]:
        assert not new['screenshot']['present'] and new['screenshot']['bytes'] == 0
        assert all(old['record_counts'][key] == new['record_counts'][key] for key in ('JOUR', 'QUES'))
    command_paths = sorted((EVIDENCE/'commands').glob('[0-9][0-9][0-9][0-9].json'))
    assert len(command_paths) == 47
    receipts = []
    for n, path in enumerate(command_paths, 1):
        command, receipt = obj(path), obj(path.with_name(path.stem+'.done.json'))
        assert command['sequence'] == receipt['sequence'] == n
        assert receipt['command_sha256'] == CHECKED[str(path)]
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        kind = 'axes' if 3 <= n <= 10 else 'button' if n <= 45 else 'capture' if n == 46 else 'finish'
        assert command['kind'] == receipt['kind'] == kind
        if n <= 45:
            assert command['duration_ms'] == receipt['duration_ms'] and 50 <= command['duration_ms'] <= 3000
        receipts.append(receipt)
    assert receipts[-1]['elapsed_seconds'] - receipts[-2]['elapsed_seconds'] >= 8
    helper = watch(EVIDENCE/'vgamepad.out').decode()
    assert [json.loads(line.split(' ', 1)[1]) for line in helper.splitlines()
            if line.startswith('WP1394_COMMAND_DONE ')] == receipts
    assert helper.rstrip().endswith('WP1394_VGAMEPAD_DONE bootstrap=0 commands=47 captured=1 finished=1')
    assert watch(EVIDENCE/'vgamepad.err') == b''
    host = obj(EVIDENCE/'host-runtime-pid.json')
    captures = sorted(EVIDENCE.glob('host-[0-9][0-9][0-9]-*.json'))
    assert len(captures) == 53
    for path in captures:
        record = obj(path)
        assert record['pid'] == host['pid'] == 33796
        assert record['host_identity_sha256'] == CHECKED[str(EVIDENCE/'host-runtime-pid.json')]
        assert not record['guest_log_read'] and not record['guest_memory_read'] and not record['native_framebuffer_proof']
        watch(path.with_suffix('.png'), record['png_sha256'])
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    marker = fields(watch(EVIDENCE/(stem+'readback.txt')).decode())
    raw = watch(EVIDENCE/(stem+'frame.ppm'))
    with Image.open(io.BytesIO(raw)) as image:
        assert image.format == 'PPM' and image.size == (1280, 720) and image.mode == 'RGB'
        pixels = image.tobytes()
    assert len(raw) == int(marker['image_bytes']) and marker['image_written'] == marker['passed'] == '1'
    fnv = 1469598103934665603
    for byte in pixels:
        fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == marker['image_hash'] == '8690f3aa32adc490'
    with Image.open(io.BytesIO(watch(EVIDENCE/'native-reloaded-interior.png'))) as image:
        assert image.size == (1280, 720) and image.tobytes() == pixels
    visual = obj(ROOT/'reports/input/wp1394-interior-preview-visual-v1.json')
    assert set(visual['observations']) <= {p.with_suffix('.png').name for p in captures} | {'native-reloaded-interior.png'}
    assert visual['two_interior_reloads_observed'] and visual['journal_persisted'] and visual['landmark_name_corrected']
    for path in EVIDENCE.rglob('*'):
        if path.is_file() and str(path.resolve()) not in CHECKED:
            watch(path)
    watch(ROOT/'tools/assess_save_preview_runtime_wp1393.py')
    watch(__file__)
    result = dict(work_package='WP-1394', evidence_integrity_passed=True, runtime_state='closed',
        original_runner_passed=False, original_failed_checks=failed,
        original_check_count=62, original_passed_checks=54, original_results_rewritten=False,
        expanded_route_count_failures=count_failures, unfulfilled_capture_gates=capture_failures,
        native_session_gate_passed=True, frozen_inputs_verified=21, derived_tools_reconstructed=2,
        completed_commands=47, owned_window_captures=53, payloads_verified=398, owner_files_verified=6,
        elapsed_seconds=base['elapsed_seconds'], ordinary_loads=3, completed_saves=2,
        cancelled_duplicate_name_save_dialog=1, ordinary_interior_transition_observed=True,
        legacy_preview_bounded_decode_observed=True, low_memory_capture_omission_observed=True,
        save_preview_pixels_verified=False, native_world_readback_verified=True,
        journal_persisted=True, saves=save_reports, preview_memory=memory, preview_decode=decode,
        screenshot_policy=policy, load_evidence=loads, save_evidence=saved, cleanup=clear, reclaim=reclaim,
        cleanup_memory_delta_bytes=deltas, native_world_capture=marker, visuals=visual,
        limitations=[
            'Original runner remains failed: five exact-count predicates conflict with the disclosed extended route; three capture predicates remain unfulfilled.',
            'Both screenshots omitted before native capture because kernel-free was below 8 MiB; interior transition and reload did not supply sufficient headroom.',
            'No admitted save-thumbnail DMA, encoding or nonblack preview presentation was exercised.',
            'Diagnostic world readback uses a separate path and does not certify save capture.',
            'Emulator mono interior scenario only; no physical PS3, stereo, Move, New Game, map or frame-rate claim.',
            'Kernel-free and libc heap samples measure different pools; released heap and cache byte counters must not be added.',
            'Previously described exterior office landmark in WP1389/1390/1393 is the Census warehouse; WP1394 door labels correct the name without modifying sealed records.'],
        physical_ps3_evidence=False, hardware_freeze_resolved=False, hardware_package_promoted=False,
        full_goal_complete=False, checked_files_sha256=CHECKED)
    output = ROOT/'reports/input/wp1394-interior-preview-review-v1.json'
    assert not output.exists(), 'Preserve prior review'
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: result[k] for k in ('original_failed_checks', 'completed_saves',
        'ordinary_loads', 'cleanup_memory_delta_bytes', 'save_preview_pixels_verified')}, indent=2))
    print('WP1394_CLOSED_REVIEW_PASS rehashed='+str(len(CHECKED)))


if __name__ == '__main__':
    main()
