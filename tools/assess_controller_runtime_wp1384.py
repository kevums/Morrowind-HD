"""Audit CLOSED controller comparison evidence; host visuals remain separate from native proof."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records
from controller_chord_wp1384 import validate_chord
from write_ps3_pregame_display_record_wp1209 import validate_record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=['control','candidate'], required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    evidence = root/f'reports/runtime/wp1384-controller-{args.variant}-rpcs3-0001'
    output = root/f'reports/input/wp1384-controller-{args.variant}-review-v1.json'
    assert not output.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        assert expected is None or sha == expected, str(path)
        checked[str(path.relative_to(root))] = sha
        return data

    def read(name):
        return watch(evidence/name).decode('utf-8-sig')

    audit = json.loads(read('post-run-payload-audit.json'))
    assert audit['selected_rpcs3_stopped'] and audit['passed']
    assert (audit['payload_count'],audit['owner_count']) == (411,6)
    base = json.loads(read('result.json'))
    scoped = json.loads(read('wp1384-controller-runtime-result.json'))
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    frozen = json.loads(watch(root/'reports/input/wp1384-controller-runtime-inputs-v1.json'))
    for path, sha in frozen['immutable_inputs_sha256'].items():
        watch(root/path, sha)
    generated = root/'artifacts/diagnostics/wp1384-controller-release-tools-v1'
    for copy, original in [('executed-runner.ps1',generated/f'run-{args.variant}.ps1'),
        ('executed-helper.py',generated/'vgamepad.py'),
        ('executed-base-runner.ps1',root/'scripts/run-game-shell-rpcs3-wp1370.ps1')]:
        assert watch(evidence/copy) == watch(original)
    loop = read('executed-base-runner.ps1').split('while (-not $process.HasExited',1)[1].split('$timedOut =',1)[0]
    assert not re.search(r'Get-Content|ReadAll|ReadToEnd|OpenRead',loop)
    native, boot, fixture = [json.loads(read(name)) for name in
        ['native-audit.json','boot-isolation.json','fixture-stage-identity.json']]
    assert native['verification_passed']
    assert native['native_identity_sha256'] == boot['native_identity_sha256'] == fixture['native_identity_sha256']
    assert scoped['eboot_sha256'] == base['eboot_sha256'] == fixture['eboot_sha256']
    selection = watch(evidence/'selected-INPUTCFG')
    validate_record(selection)
    assert scoped['display_profile'] == 0 and selection[8:12] == bytes((0,21,1,64))
    for name in ['selected-PARAM.SFO','effective-config.yml','host-runtime-pid.json','RPCS3.log']:
        watch(evidence/name)
    tty, helper = read('TTY.log'), read('vgamepad.out')
    assert read('vgamepad.err') == ''
    commands = []
    for path in sorted((evidence/'commands').glob('*.json')):
        if not re.fullmatch(r'\d{4}',path.stem):
            continue
        raw = watch(path)
        command = json.loads(raw)
        receipt = json.loads(watch(path.with_name(path.stem+'.done.json')))
        assert command['sequence'] == receipt['sequence'] == len(commands)+1
        assert hashlib.sha256(raw).hexdigest() == receipt['command_sha256']
        assert receipt['kind'] == command['kind']
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        if command['kind'] == 'stick_button':
            validate_chord(command)
            phases = receipt['phases']
            assert [p['phase'] for p in phases] == ['stick','button_with_stick','neutral']
            assert phases[1]['monotonic_seconds']-phases[0]['monotonic_seconds'] >= command['lead_ms']/1000
            assert phases[2]['monotonic_seconds']-phases[1]['monotonic_seconds'] >= (command['duration_ms']-command['lead_ms'])/1000
        commands.append(dict(command=command,receipt=receipt))
    assert len(commands) == len(re.findall(r'^WP1373_COMMAND_DONE ',helper,re.M))
    assert commands[-1]['command']['kind'] == 'finish'
    hosts = []
    for path in sorted(evidence.glob('host-????.json')):
        report = json.loads(watch(path))
        assert not report['guest_log_read'] and not report['guest_memory_read']
        assert not report['native_framebuffer_proof']
        watch(path.with_suffix('.png'),report['png_sha256'])
        hosts.append(report)
    images = []
    for stem in ['openmw_ps3_wp1298_nearby_', 'openmw_ps3_wp1182_post_chargen_visible_ui_',
                 'openmw_ps3_wp1324_later_1','openmw_ps3_wp1324_later_2','openmw_ps3_wp1324_later_3']:
        marker = stem+('readback.txt' if stem.endswith('_') else '.txt')
        ppm = stem+('frame.ppm' if stem.endswith('_') else '.ppm')
        if not (evidence/ppm).exists():
            continue
        rows = records(read(marker),'OPENMW_PS3_NATIVE_WORLD_READBACK')
        assert len(rows) == 1 and rows[0]['image_written'] == '1'
        raw = watch(evidence/ppm)
        width,height,pixels = read_p6(evidence/ppm)
        assert len(raw) == int(rows[0]['image_bytes'])
        fnv = 1469598103934665603
        for byte in pixels:
            fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == rows[0]['image_hash']
        png = (evidence/ppm).with_suffix('.verified.png')
        assert not png.exists()
        Image.frombytes('RGB',(width,height),pixels).save(png)
        with Image.open(png) as image:
            assert image.mode == 'RGB' and image.size == (width,height) and image.tobytes() == pixels
        watch(png)
        images.append(dict(ppm=ppm,png=str(png),width=width,height=height,
                           marker=rows[0],fnv_verified=True,lossless_verified=True))
    errors = [line for line in tty.splitlines() if any(k in line for k in
        ['UI_STAGING_OOM','UI_REJECT','UI_FAILURE','MyGUI fatal error','Error in frame','Failed to load saved game'])]
    waits = records(read('openmw_ps3_w1372_rsx_wait_trace.txt'),'OPENMW_PS3_RSX_WAIT')
    watch(__file__)
    result = dict(work_package='WP-1384',variant=args.variant,evidence=str(evidence),
        closed_and_audited=True,scoped_checks=len(scoped['checks']),scoped_passed=scoped['passed'],
        failed_checks=[k for k,v in scoped['checks'].items() if not v],
        generic_session_gate_passed=base['passed'],eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'],commands=commands,host_captures=hosts,
        native_images=images,fatal_lines=base['fatal_lines'],cell_enomem_lines=base['cell_enomem_lines'],
        ui_errors=errors,wait_trace=waits,visual_drift_assessment_pending=True,
        hardware_fps_verified=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in
        ['checked_files_sha256','commands','host_captures','native_images','wait_trace']},indent=2))


if __name__ == '__main__':
    main()
