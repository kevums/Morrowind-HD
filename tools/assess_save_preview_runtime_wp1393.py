"""Audit CLOSED WP1393, preserving the original failed menu-focus gate."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import struct

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/runtime/wp1393-save-preview-0001'
RUNTIME = ROOT/'artifacts/diagnostics/wp1393-save-preview-live-0001'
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


def fields(line):
    return dict(re.findall(r'(\w+)=([^\s]+)', line))


def rows(lines, marker):
    return [dict(line=n, text=line, fields=fields(line))
            for n, line in enumerate(lines, 1) if marker in line]


def save_info(raw):
    """Read bounded ESM3 metadata, including an absent or empty optional SCRN."""
    offset = 0
    counts = Counter()
    metadata = None
    chargen = None
    screenshot = None
    while offset < len(raw):
        assert offset + 16 <= len(raw)
        tag, size, _, _ = struct.unpack_from('<4sIII', raw, offset)
        end = offset + 16 + size
        assert end <= len(raw)
        counts[tag.decode('ascii')] += 1
        if tag in (b'SAVE', b'GLOB'):
            cursor = offset + 16
            subs = []
            while cursor < end:
                assert cursor + 8 <= end
                name, length = struct.unpack_from('<4sI', raw, cursor)
                assert cursor + 8 + length <= end
                subs.append((name, raw[cursor+8:cursor+8+length]))
                cursor += 8 + length
            values = dict(subs)
            if tag == b'SAVE':
                assert metadata is None
                assert sum(k == b'SCRN' for k, _ in subs) <= 1
                screenshot = values.get(b'SCRN', b'')
                metadata = dict(
                    name=values[b'PLNA'].rstrip(b'\0').decode(),
                    level=struct.unpack('<i', values[b'PLLE'])[0],
                    cell=values[b'PLCE'].rstrip(b'\0').decode(),
                    description=values[b'DESC'].rstrip(b'\0').decode(),
                    dependencies=[v.rstrip(b'\0').decode() for k, v in subs if k == b'DEPE'],
                    screenshot_subrecord_present=b'SCRN' in values,
                    screenshot_bytes=len(screenshot))
            if tag == b'GLOB' and values.get(b'NAME') == b'\x02CharGenState':
                assert chargen is None and values[b'FNAM'] == b'f'
                chargen = struct.unpack('<f', values[b'FLTV'])[0]
        offset = end
    assert counts['TES3'] == counts['SAVE'] == counts['PLAY'] == 1
    assert metadata['name'] == '1' and metadata['level'] == 1 and metadata['cell'] == 'Seyda Neen'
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
    frozen = obj(ROOT/'reports/input/wp1393-save-preview-inputs-v1.json')
    assert len(frozen) == 21
    for path, digest in frozen.items():
        watch(path, digest)
    derivation = obj(ROOT/'reports/input/wp1393-save-preview-tool-derivation-v1.json')
    assert len(derivation['derivations']) == 3
    for row in derivation['derivations']:
        text = watch(ROOT/row['source'], row['source_sha256']).decode().replace('\r\n', '\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == watch(ROOT/row['output'], row['output_sha256'])
    for copy, source in (
            ('executed-runner.ps1', 'scripts/run-save-preview-rpcs3-wp1393.ps1'),
            ('executed-base-runner.ps1', 'scripts/run-native-session-rpcs3-wp1390.ps1'),
            ('executed-helper.py', 'scripts/wp1393-vgamepad-ui.py')):
        watch(EVIDENCE/copy, CHECKED[str(ROOT/source)])
    base = obj(EVIDENCE/'result.json')
    original = obj(EVIDENCE/'wp1393-save-preview-result.json')
    failed = [k for k, v in original['checks'].items() if not v]
    assert failed == ['menu_layout'] and not original['passed']
    assert original['base_runner_exit_code'] == 0 and base['passed']
    assert base['session_contract'] == 'ordinary-native-single-player-or-tes3mp'
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    assert not base['timed_out'] and base['process_alive_after_grace']
    assert base['fatal_lines'] == base['cell_enomem_lines'] == 0
    identity = obj(EVIDENCE/'hardware-stage-identity.json')
    native = obj(EVIDENCE/'native-audit.json')
    boot = obj(EVIDENCE/'boot-isolation.json')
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
    assert 'phase=layout state=0 chargen=0' in tty
    assert 'LEGACY_GL_REJECT op=glReadPixels' not in tty
    assert 'UI_STAGING_OOM' not in tty and 'StagingAllocationFailed' not in tty
    assert 'Starting a new game' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty
    loads = rows(lines, 'Reading save file ')
    headers = rows(lines, 'Loading saved game ')
    assert len(loads) == len(headers) == 2
    assert 'Day_2___17_Last_Seed_2_p_m_' in loads[0]['text']
    assert 'Day_2___17_Last_Seed_3_p_m_' in loads[1]['text']
    decode = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_DECODE ')
    memory = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_MEMORY ')
    captured = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_IMAGE ')
    assert len(decode) == 1 and decode[0]['fields'] == dict(schema='1', decoded='1', width='259', height='133', bytes='14069')
    assert len(memory) == 2 and [r['fields']['phase'] for r in memory] == ['decode', 'capture']
    admission = memory[1]['fields']
    assert admission == dict(schema='1', phase='capture', query='0', kernel_free='9019392', reserve='8388608', additional='2097152', admitted='0')
    assert len(captured) == 1 and captured[0]['fields'] == dict(schema='1', width='0', height='0', captured='0')
    assert decode[0]['line'] < loads[0]['line'] < memory[1]['line'] < loads[1]['line']
    saved = rows(lines, "'Day 2 - 17 Last Seed 3 p.m.' is saved in")
    assert len(saved) == 1 and memory[1]['line'] < captured[0]['line'] < saved[0]['line'] < loads[1]['line']
    assert "Selected save file 'Day_2___17_Last_Seed_3_p_m_.omwsave' has no savegame screenshot" in tty
    clear = rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_MEMORY ')
    reclaim = rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM ')
    assert [r['fields']['stage'] for r in clear] == ['begin', 'cells_unloaded', 'native_cache_cleared',
        'terrain_views_cleared', 'unrefs_drained', 'resource_caches_cleared', 'allocator_trimmed']
    assert len(reclaim) == 1 and clear[-1]['line'] < reclaim[0]['line'] < loads[1]['line']
    assert reclaim[0]['fields']['readback_released'] == '1'
    delta = {k: int(clear[-1]['fields'][k])-int(clear[0]['fields'][k]) for k in ('kernel_free', 'allocated', 'free', 'arena')}
    source = watch(identity['save_fixture'], identity['save_fixture_sha256'])
    save_root = RUNTIME/'stage/USRDIR/userdata/openmw/saves/1'
    saves = sorted(save_root.glob('*.omwsave'))
    assert len(saves) == 2
    save_reports = []
    for path in saves:
        raw = watch(path)
        info = save_info(raw)
        info.update(path=str(path), sha256=CHECKED[str(path)])
        save_reports.append(info)
    old, new = save_reports
    assert watch(saves[0]) == source and old['bytes'] == 104630
    assert old['screenshot']['width'] == 1280 and old['screenshot']['height'] == 658
    assert old['screenshot']['all_pixels_black'] and old['screenshot']['bytes'] == 14069
    assert not new['screenshot']['present'] and new['screenshot']['bytes'] == 0
    assert old['record_counts']['JOUR'] == new['record_counts']['JOUR']
    assert old['record_counts']['QUES'] == new['record_counts']['QUES']
    command_paths = sorted((EVIDENCE/'commands').glob('[0-9][0-9][0-9][0-9].json'))
    assert len(command_paths) == 22
    receipts = []
    for n, path in enumerate(command_paths, 1):
        command = obj(path)
        receipt = obj(path.with_name(path.stem+'.done.json'))
        assert command['sequence'] == receipt['sequence'] == n
        assert receipt['command_sha256'] == CHECKED[str(path)]
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert command['kind'] == receipt['kind'] == ('button' if n <= 20 else 'capture' if n == 21 else 'finish')
        if n <= 20:
            assert command['duration_ms'] == receipt['duration_ms'] and 50 <= command['duration_ms'] <= 3000
        receipts.append(receipt)
    assert receipts[-1]['elapsed_seconds'] - receipts[-2]['elapsed_seconds'] >= 8
    helper = watch(EVIDENCE/'vgamepad.out').decode()
    logged_receipts = [json.loads(line.split(' ', 1)[1]) for line in helper.splitlines() if line.startswith('WP1393_COMMAND_DONE ')]
    assert logged_receipts == receipts
    assert helper.rstrip().endswith('WP1393_VGAMEPAD_DONE bootstrap=0 commands=22 captured=1 finished=1')
    assert watch(EVIDENCE/'vgamepad.err') == b''
    host = obj(EVIDENCE/'host-runtime-pid.json')
    captures = sorted(EVIDENCE.glob('host-[0-9][0-9][0-9]-*.json'))
    assert len(captures) == 28
    for path in captures:
        record = obj(path)
        assert record['pid'] == host['pid'] == 35672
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
    assert f'{fnv:016x}' == marker['image_hash']
    with Image.open(io.BytesIO(watch(EVIDENCE/'native-reloaded-world.png'))) as image:
        assert image.size == (1280, 720) and image.tobytes() == pixels
    visual = obj(ROOT/'reports/input/wp1393-save-preview-visual-v1.json')
    assert set(visual['observations']) <= {p.with_suffix('.png').name for p in captures} | {'native-reloaded-world.png'}
    assert visual['ordinary_reload_observed'] and visual['nearby_office_retained'] and visual['journal_persisted']
    for path in EVIDENCE.rglob('*'):
        if path.is_file() and str(path.resolve()) not in CHECKED:
            watch(path)
    watch(__file__)
    result = dict(work_package='WP-1393', evidence_integrity_passed=True,
        runtime_state='closed', original_runner_passed=False, original_failed_checks=failed,
        original_check_count=len(original['checks']), original_passed_checks=len(original['checks'])-1,
        original_results_rewritten=False, native_session_gate_passed=True,
        frozen_inputs_verified=21, derived_tools_reconstructed=3, completed_commands=22,
        owned_window_captures=28, payloads_verified=398, owner_files_verified=6,
        elapsed_seconds=base['elapsed_seconds'], ordinary_save_reload_observed=True,
        legacy_preview_bounded_decode_observed=True, low_memory_capture_omission_observed=True,
        save_preview_pixels_verified=False, native_world_readback_verified=True,
        nearby_office_retained=True, journal_persisted=True, saves=save_reports,
        preview_memory=memory, preview_decode=decode, preview_image=captured,
        load_evidence=loads, save_evidence=saved, cleanup=clear, reclaim=reclaim,
        cleanup_memory_delta_bytes=delta, native_world_capture=marker, visuals=visual,
        limitations=[
            'Original runner remains failed solely because menu_layout expects New Game focus; a present save correctly seeds Load.',
            'Old save thumbnail is genuinely all black; bounded decode proves dimensions and responsiveness, not color or orientation.',
            'New optional thumbnail was omitted at 9019392 kernel-free bytes to preserve the 8 MiB floor plus 2 MiB allowance.',
            'No admitted native save-thumbnail DMA/encoding or nonblack preview presentation was exercised.',
            'One stationary mono save/reload cycle. No physical PS3, stereo, Move, New Game, full-world, map or frame-rate validation.',
            'Native world diagnostic readback is a separate path from the unexercised admitted save-thumbnail capture.',
            'Kernel-free and libc heap samples are different measures; cache accounting must not be added to allocator deltas.'],
        physical_ps3_evidence=False, hardware_freeze_resolved=False,
        hardware_package_promoted=False, full_goal_complete=False, checked_files_sha256=CHECKED)
    output = ROOT/'reports/input/wp1393-save-preview-review-v1.json'
    assert not output.exists(), 'Keep prior reviews; choose a new version'
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: result[k] for k in ('evidence_integrity_passed', 'original_passed_checks',
        'original_check_count', 'original_failed_checks', 'ordinary_save_reload_observed',
        'low_memory_capture_omission_observed', 'save_preview_pixels_verified', 'cleanup_memory_delta_bytes')}, indent=2))
    print('WP1393_CLOSED_REVIEW_PASS rehashed='+str(len(CHECKED))+' original_failure_preserved=1')


if __name__ == '__main__':
    main()
