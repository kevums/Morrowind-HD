"""Review only closed nighttime map observations and verify native frame pixels."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--role', choices=('control', 'candidate'), required=True)
    args = parser.parse_args()
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/NH'], text=True).lower()
    evidence = ROOT/f'reports/runtime/wp1420-map-{args.role}-0002'
    output = ROOT/f'reports/renderer/wp1420-map-{args.role}-review-v2.json'
    assert not output.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); raw = path.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return raw

    def load(path): return json.loads(watch(path))
    closure = load(evidence/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
    assert closure['guest_logs_read_only_after_exit'] and not closure['rpcs3_running']
    frozen = load(ROOT/'reports/input/wp1420-map-runtime-inputs-v2.json')
    for path, h in frozen['checked_files_sha256'].items(): watch(path, h)
    scoped = load(evidence/'wp1420-map-sun-runtime-result.json')
    base = load(evidence/'result.json')
    fixture = load(evidence/'fixture-stage-identity.json')
    payload = load(evidence/'post-run-payload-audit.json')
    assert payload['selected_rpcs3_stopped'] and payload['passed']
    assert (payload['payload_count'], payload['owner_count']) == (402, 6)
    assert fixture['role'] == args.role and not fixture['distributable']
    assert fixture['eboot_sha256'] == scoped['eboot_sha256'] == base['eboot_sha256']
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    for copy, original in [('executed-runner.ps1', f'scripts/run-map-sun-{args.role}-v2-rpcs3-wp1420.ps1'),
        ('executed-helper.py', 'scripts/wp1420-map-sun-pad-v2.py'),
        ('executed-base-runner.ps1', 'scripts/run-game-shell-rpcs3-wp1370.ps1')]:
        assert watch(evidence/copy) == watch(ROOT/original)
    schedule = load(ROOT/'tests/fixtures/wp1420-night-map-sequence-v2.json')
    commands = []
    for sequence, planned in enumerate(schedule, 1):
        path = evidence/'commands'/f'{sequence:04d}.json'
        raw = watch(path); receipt = load(path.with_name(f'{sequence:04d}.done.json'))
        assert json.loads(raw) == dict(sequence=sequence, **planned)
        assert receipt['command_sha256'] == hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        assert receipt['snapshot_exit_code'] is None
        commands.append(receipt)
    tty = watch(evidence/'TTY.log').decode('utf-8-sig', errors='replace')
    watch(evidence/'RPCS3.log'); watch(evidence/'vgamepad.out')
    helper_error = watch(evidence/'vgamepad.err').decode('utf-8-sig')
    names = [('openmw_ps3_wp1298_nearby_readback.txt', 'openmw_ps3_wp1298_nearby_frame.ppm')]
    names += [(f'openmw_ps3_wp1324_later_{i}.txt', f'openmw_ps3_wp1324_later_{i}.ppm') for i in (1, 2, 3)]
    names += [('openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt', 'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm')]
    images = []
    for marker_name, frame_name in names:
        if not (evidence/marker_name).exists() or not (evidence/frame_name).exists(): continue
        marker, = records(watch(evidence/marker_name).decode(), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
        raw = watch(evidence/frame_name); width, height, pixels = read_p6(evidence/frame_name)
        assert len(raw) == int(marker['image_bytes']) and marker['image_written'] == '1'
        fnv = 1469598103934665603
        for byte in pixels: fnv = ((fnv ^ byte)*1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == marker['image_hash']
        assert (width, height) == (1280, 720)
        png = (evidence/frame_name).with_suffix('.verified.png'); assert not png.exists()
        Image.frombytes('RGB', (width, height), pixels).save(png)
        with Image.open(png) as image:
            assert image.mode == 'RGB' and image.size == (width, height) and image.tobytes() == pixels
        watch(png)
        images.append(dict(png=str(png), png_sha256=checked[str(png.resolve())],
            frame=frame_name, width=width, height=height, fnv_verified=True,
            lossless_conversion_verified=True, marker=marker, visually_inspected=False))
    captures = records(tty, 'OPENMW_PS3_LOCAL_MAP_CAPTURE')
    failed = [name for name, value in scoped['checks'].items() if not value]
    result = dict(work_package='WP-1420', role=args.role, scoped_passed=scoped['passed'],
        failed_checks=failed, inherited_base_passed=base['passed'], elapsed_seconds=base['elapsed_seconds'],
        eboot_sha256=fixture['eboot_sha256'], commands=commands, images=images,
        all_five_native_captures_verified=len(images) == 5, helper_error=helper_error,
        local_map_captures=captures, local_map_published=sum(row['published'] == '1' for row in captures),
        diagnostic_night_and_static_actors_requested=True, ai_state_read_directly=False,
        exact_guest_clock_read=False, runtime_visual_acceptance=False,
        physical_ps3_tested=False, fps_established=False, checked_files_sha256=checked)
    watch(__file__)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k: result[k] for k in ('role', 'scoped_passed', 'failed_checks',
        'all_five_native_captures_verified', 'local_map_published', 'elapsed_seconds')}, indent=2))


if __name__ == '__main__':
    main()
