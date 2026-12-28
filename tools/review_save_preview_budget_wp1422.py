"""Verify closed save-preview observations without reading a live guest."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=int, choices=(1, 2), required=True)
    run = parser.parse_args().run
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    evidence = ROOT/f'reports/runtime/wp1422-save-preview-{run:04d}'
    output = ROOT/f'reports/renderer/wp1422-save-preview-review-v{run}.json'
    assert not output.exists()
    checked = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return raw
    def load(path): return json.loads(watch(path))
    closure = load(evidence/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert closure['guest_logs_read_only_after_exit'] and not closure['rpcs3_running']
    frozen = load(ROOT/f'reports/input/wp1422-runtime-inputs-v{run}.json')
    for path, digest in frozen['checked_files_sha256'].items(): watch(path, digest)
    scoped = load(evidence/'wp1422-save-preview-budget-result.json')
    base = load(evidence/'result.json')
    fixture = load(evidence/'hardware-stage-identity.json')
    payload = load(evidence/'post-run-payload-audit.json')
    assert payload['selected_rpcs3_stopped'] and payload['passed']
    assert (payload['payload_count'], payload['owner_count']) == (399, 6)
    assert not fixture['distributable']
    assert fixture['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    for copy, original in [('executed-runner.ps1', 'scripts/run-save-preview-budget-rpcs3-wp1422.ps1'),
        ('executed-helper.py', 'scripts/wp1422-vgamepad-ui.py'),
        ('executed-base-runner.ps1', 'scripts/run-native-session-rpcs3-wp1390.ps1')]:
        assert watch(evidence/copy) == watch(ROOT/original)
    commands = []
    for path in sorted((evidence/'commands').glob('*.json')):
        if not re.fullmatch(r'\d{4}\.json', path.name): continue
        raw = watch(path)
        receipt = load(path.with_name(path.stem+'.done.json'))
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        commands.append(json.loads(raw))
    assert len(commands) == 8
    assert [(c['kind'], c.get('button')) for c in commands] == [
        ('button','a'), ('button','a'), ('button','start'), ('button','a'),
        ('capture',None), ('button','b'), ('button','b'), ('finish',None)]
    tty = watch(evidence/'TTY.log').decode('utf-8-sig', errors='replace')
    watch(evidence/'RPCS3.log'); watch(evidence/'vgamepad.out')
    helper_error = watch(evidence/'vgamepad.err').decode('utf-8-sig')
    assert not helper_error.strip()
    marker, = records(watch(evidence/'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt').decode(), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
    frame = evidence/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm'
    raw = watch(frame); width, height, pixels = read_p6(frame)
    assert len(raw) == int(marker['image_bytes']) and marker['image_written'] == '1'
    fnv = 1469598103934665603
    for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
    assert f'{fnv:016x}' == marker['image_hash']
    assert (width, height) == (1280, 720)
    png = frame.with_suffix('.verified.png'); assert not png.exists()
    Image.frombytes('RGB', (width, height), pixels).save(png)
    with Image.open(png) as image:
        assert image.mode == 'RGB' and image.size == (width, height) and image.tobytes() == pixels
    watch(png)
    failed = [name for name, value in scoped['checks'].items() if not value]
    assert failed == (['bounded_decoder_used'] if run == 1 else [])
    assert bool(scoped['passed']) == (run == 2)
    budgets = records(tty, 'OPENMW_PS3_SAVE_PREVIEW_BUDGET')
    admissions = records(tty, 'OPENMW_PS3_SAVE_PREVIEW_MEMORY')
    if run == 2:
        assert len(budgets) == 2
        for row in budgets:
            assert 0 < int(row['arena_peak']) <= 163840
            assert int(row['workspace']) + 103341 + 32768 <= 327680
            assert row['arena_exhausted'] == '0' and row['decoded'] == '1'
    watch(__file__)
    result = dict(work_package='WP-1422', run=run, scoped_passed=scoped['passed'],
        checks_passed=len(scoped['checks'])-len(failed), checks_total=len(scoped['checks']), failed_checks=failed,
        inherited_base_passed=base['passed'], elapsed_seconds=base['elapsed_seconds'],
        eboot_sha256=fixture['eboot_sha256'], commands=commands, budget_records=budgets, admission_records=admissions,
        frame_png=str(png), frame_fnv_verified=True, lossless_conversion_verified=True,
        visual_inspection_recorded_separately=True, physical_ps3_tested=False, fps_established=False,
        low_memory_boundary_only_tested_in_host_harness=True, checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: result[k] for k in ('run', 'scoped_passed', 'failed_checks', 'checks_passed', 'checks_total', 'frame_png')}, indent=2))


if __name__ == '__main__': main()
