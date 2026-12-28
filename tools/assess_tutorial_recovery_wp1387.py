"""Audit CLOSED WP1387 evidence, preserving both helper failures and visual limits."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import struct

from PIL import Image
from assess_tutorial_observation_wp1387 import STAGES, records, read_p6, validate_record

ROOT = Path(__file__).resolve().parents[1]


def save_summary(data):
    """Bounded ESM3 record/subrecord reader; expose metadata, not owner content."""
    counts = Counter()
    meta = None
    chargen = None
    offset = 0
    while offset < len(data):
        assert offset + 16 <= len(data)
        tag, size, _, _ = struct.unpack_from('<4sIII', data, offset)
        begin = offset + 16
        end = begin + size
        assert end <= len(data)
        counts[tag.decode('ascii')] += 1
        if tag in (b'SAVE', b'GLOB'):
            subs = []
            cursor = begin
            while cursor < end:
                assert cursor + 8 <= end
                name, length = struct.unpack_from('<4sI', data, cursor)
                assert cursor + 8 + length <= end
                subs.append((name, data[cursor+8:cursor+8+length]))
                cursor += 8 + length
            fields = dict(subs)
            if tag == b'SAVE':
                assert meta is None
                meta = dict(name=fields[b'PLNA'].rstrip(b'\0').decode(),
                    level=struct.unpack('<i', fields[b'PLLE'])[0],
                    cell=fields[b'PLCE'].rstrip(b'\0').decode(),
                    description=fields[b'DESC'].rstrip(b'\0').decode(),
                    dependencies=[v.rstrip(b'\0').decode() for k,v in subs if k==b'DEPE'],
                    screenshot_bytes=len(fields[b'SCRN']))
            if tag == b'GLOB' and fields.get(b'NAME') == b'\x02CharGenState':
                assert chargen is None and fields[b'FNAM'] == b'f'
                chargen = struct.unpack('<f', fields[b'FLTV'])[0]
        offset = end
    assert counts['TES3'] == counts['SAVE'] == counts['PLAY'] == 1
    assert meta['name'] == '1' and meta['level'] == 1 and meta['cell'] == 'Seyda Neen'
    assert {'Morrowind.esm','Tribunal.esm','Bloodmoon.esm'} <= set(meta['dependencies'])
    assert counts['JOUR'] > 0 and counts['QUES'] > 0 and chargen == -1.0
    return dict(bytes=len(data), metadata=meta, record_counts=counts, chargen_state=chargen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--visual', type=Path, required=True)
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--png', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists() and not args.png.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return data

    def read(name):
        return watch(evidence/name).decode('utf-8-sig')

    def obj(name):
        return json.loads(read(name))

    audit = obj('post-run-payload-audit.json')
    assert audit['passed'] and audit['selected_rpcs3_stopped']
    assert audit['payload_count'] == 398 and audit['owner_count'] == 6
    scoped, base = obj('wp1387-tutorial-result.json'), obj('result.json')
    failures = [k for k,v in scoped['checks'].items() if not v]
    assert failures == ['controller_helper_completed','capture_ready_emitted']
    assert len(scoped['checks']) == 50 and not scoped['passed'] and not base['passed']
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    assert not base['timed_out'] and base['fatal_lines'] == base['cell_enomem_lines'] == 0
    frozen = json.loads(watch(args.inputs))
    for path, digest in frozen.items():
        watch(path, digest)
    for copy, source in (
        ('executed-runner.ps1','scripts/run-tutorial-observation-rpcs3-wp1387.ps1'),
        ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1387.ps1'),
        ('executed-helper.py','scripts/wp1387-vgamepad-ui.py'),
        ('executed-recovery-helper.py','scripts/wp1387-vgamepad-recovery.py')):
        assert watch(evidence/copy) == watch(ROOT/source)
    derivation = json.loads(watch(ROOT/'reports/input/wp1387-observation-tool-derivation.json'))
    for row in derivation['derivations']:
        text = watch(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old']) == change['count']
            text = text.replace(change['old'], change['new'])
        assert text.encode() == watch(ROOT/row['output'], row['output_sha256'])
    recovery_derivation = json.loads(watch(ROOT/'reports/input/wp1387-pad-recovery-derivation.json'))
    watch(ROOT/recovery_derivation['source'], recovery_derivation['source_sha256'])
    watch(ROOT/recovery_derivation['output'], recovery_derivation['output_sha256'])
    native, hardware, boot = obj('native-audit.json'), obj('hardware-stage-identity.json'), obj('boot-isolation.json')
    assert native['verification_passed'] and native['work_package'] == 'WP-1386'
    assert native['native_identity_sha256'] == hardware['native_identity_sha256'] == boot['native_identity_sha256']
    assert hardware['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    selection = watch(evidence/'selected-INPUTCFG')
    validate_record(selection)
    assert selection[8:12] == bytes((0,21,1,64))
    runner = read('executed-base-runner.ps1')
    loop = runner.split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead',loop)
    helper, recovery = read('vgamepad.out'), read('recovery.out')
    error = read('vgamepad.err')
    assert 'PermissionError' in error and '0015.json' in error
    assert not read('recovery.err').strip()
    assert 'WP1387_RECOVERY_READY resumed_after=14 clock_epoch=recovery' in recovery
    assert recovery.rstrip().endswith('WP1373_VGAMEPAD_DONE bootstrap=0 commands=154 captured=0 finished=0')
    assert 'WP1373_VGAMEPAD_READY user_index=1' in helper and 'WP1373_VGAMEPAD_READY user_index=1' in recovery
    log_receipts = lambda text: [json.loads(l.split(' ',1)[1]) for l in text.splitlines() if l.startswith('WP1373_COMMAND_DONE ')]
    original_receipts, recovery_receipts = log_receipts(helper), log_receipts(recovery)
    assert len(original_receipts) == 14 and len(recovery_receipts) == 140
    receipts = []
    assert len(list((evidence/'commands').glob('*.json'))) == 309
    for sequence in range(1,155):
        raw = watch(evidence/f'commands/{sequence:04d}.json')
        command, receipt = json.loads(raw), obj(f'commands/{sequence:04d}.done.json')
        assert command['sequence'] == receipt['sequence'] == sequence
        assert command['kind'] == receipt['kind'] and command['kind'] in {'button','axes','trigger'}
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert receipt['duration_ms'] == command['duration_ms'] and command['note']
        assert 50 <= command['duration_ms'] <= 3000
        assert receipt.get('helper_epoch') == (None if sequence<=14 else 'recovery')
        receipts.append(receipt)
    assert receipts == original_receipts + recovery_receipts
    for epoch in (original_receipts,recovery_receipts):
        times = [r['elapsed_seconds'] for r in epoch]
        assert times == sorted(times)
    pending = obj('commands/0155.json')
    assert pending['sequence']==155 and pending['button']=='b' and pending['duration_ms']==600
    assert not (evidence/'commands/0155.done.json').exists()
    terminal, identity = obj('host-terminal-completion.json'), obj('host-runtime-pid.json')
    assert terminal['last_receipted_command']==154 and terminal['pending_undelivered_command']==155
    assert not terminal['guest_log_read'] and not terminal['input_replayed']
    assert terminal['pid'] == identity['pid'] == 36428
    assert (datetime.fromisoformat(terminal['stop_requested_utc'].replace('Z','+00:00'))-
        datetime.fromisoformat(terminal['capture_requested_utc'].replace('Z','+00:00'))).total_seconds() >= 8
    tty = read('TTY.log'); read('RPCS3.log')
    progress = records(read('openmw_ps3_w1375_new_game_trace.txt'),'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert progress == records(tty,'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert [int(r['sequence']) for r in progress] == list(range(1,41))
    assert [r['stage'] for r in progress] == STAGES
    times = [int(r['sampled_us']) for r in progress]
    assert times == sorted(times)
    assert 'OSK_AUTOCOMMIT' not in tty and 'CHARGEN_COMPLETION_ACTION' not in tty
    gpu = records(read('openmw_ps3_w1374_gpu_progress.txt'),'OPENMW_PS3_FIRST_FRAME_GPU')
    assert any(r['event']=='flip_complete' and r['queued_value']==r['command_observed']==r['backend_observed'] for r in gpu)
    stem = 'openmw_ps3_wp1182_post_chargen_visible_ui_'
    assert read(stem+'readback_ready.txt') == 'WP1387 host terminal native capture request\n'
    markers = records(read(stem+'readback.txt'),'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(markers)==1 and markers[0]['image_written']=='1'
    raw = watch(evidence/(stem+'frame.ppm'))
    width,height,pixels = read_p6(evidence/(stem+'frame.ppm'))
    assert (width,height)==(1280,720) and len(raw)==int(markers[0]['image_bytes'])
    fnv=1469598103934665603
    for byte in pixels: fnv=((fnv^byte)*1099511628211)&0xffffffffffffffff
    assert f'{fnv:016x}'==markers[0]['image_hash']
    Image.frombytes('RGB',(width,height),pixels).save(args.png)
    with Image.open(args.png) as image:
        assert image.tobytes()==pixels
    visual = json.loads(watch(args.visual))
    captures=[]
    for path in sorted(evidence.glob('host-[0-9][0-9][0-9][0-9].json')):
        capture = json.loads(watch(path))
        assert capture['pid']==identity['pid'] and capture['host_identity_sha256']==checked[str((evidence/'host-runtime-pid.json').resolve())]
        assert not capture['guest_log_read'] and not capture['guest_memory_read']
        watch(path.with_suffix('.png'),capture['png_sha256'])
        captures.append(path.with_suffix('.png').name)
    assert len(captures)==167 and set(visual['observations'])<=set(captures)
    save = save_summary(watch(args.save))
    assert args.save.name in tty and "Loading saved game 'Day 2 - 17 Last Seed 3 p.m.' for character '1'" in tty
    after_load = tty.split('Reading save file '+args.save.name,1)[1]
    residency = records(after_load,'OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE')
    assert residency and all(r['memory_blocked']=='1' and r['activated']=='0' for r in residency)
    watch(args.png); watch(__file__)
    result=dict(work_package='WP-1387',closed_and_audited=True,evidence_integrity_passed=True,
        original_runner_passed=False,original_checks_passed=48,original_check_count=50,
        original_failed_checks=failures,generic_session_gate_passed=False,
        full_chargen_visually_completed=visual['full_chargen_visually_completed'],
        save_reload_visual_passed=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        native_identity_sha256=native['native_identity_sha256'],eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'],new_game_dispatch_seconds=(times[-1]-times[0])/1e6,
        sealed_inputs_unchanged=len(frozen),generated_tools_reconstructed=5,
        completed_controller_commands=154,pending_undelivered_command=155,
        original_helper_read_failure=True,recovery_helper_deadline_reached=True,
        host_terminal_capture_and_stop=True,frame_marker=markers[0],pixel_fnv_verified=True,
        owned_window_captures=len(captures),save=save,
        loaded_save_residency_records=len(residency),loaded_save_residency_first=residency[0],
        loaded_save_residency_last=residency[-1],
        visual_observations=visual,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','visual_observations')},indent=2))


if __name__=='__main__': main()
