#!/usr/bin/env python3
"""Review only CLOSED map/menu captures; keep measurement separate from acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics


def records(text, name):
    return [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in text.splitlines() if line.startswith(name + ' ')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    evidence = args.evidence.resolve(strict=True)
    checked = {}
    def read(name):
        path = evidence / name
        data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')
    audit = json.loads(read('post-run-payload-audit.json'))
    runner = json.loads(read('wp1310-runner-result.json'))
    base = json.loads(read('result.json'))
    assert audit['selected_rpcs3_stopped'] and audit['passed'] and audit['payload_count'] == 411 and audit['owner_count'] == 6
    assert all(runner[k] for k in ('runtime_stopped', 'runtime_collected', 'input_state_restored', 'temporary_profile_removed'))
    assert runner['map_menu_probe'] and runner['expected_eboot_sha256'] == base['eboot_sha256']
    tty = read('TTY.log')
    read('RPCS3.log')
    helper = read('idle-pad.out')
    read('idle-pad.err')
    actions = [line for line in helper.splitlines() if 'WP1355_PAD_ACTION' in line]
    captures = records(tty, 'OPENMW_PS3_WP1324_LATE_READBACK')
    passes = records(tty, 'OPENMW_PS3_WP1324_LATE_RENDER_PASS')
    images = []
    for ordinal in range(1, 4):
        ppm = evidence / f'openmw_ps3_wp1324_later_{ordinal}.ppm'
        if not ppm.exists(): continue
        marker = records(read(f'openmw_ps3_wp1324_later_{ordinal}.txt'), 'OPENMW_PS3_NATIVE_WORLD_READBACK')
        assert len(marker) == 1
        marker = marker[0]
        joined = [row for row in captures if row['ordinal'] == str(ordinal)]
        render = [row for row in passes if row['sample'] == str(ordinal)]
        assert len(joined) == len(render) == 1
        assert joined[0]['frame'] == render[0]['frame']
        assert render[0]['camera_name'] == 'SceneCam' and render[0]['perspective'] == '1'
        data = ppm.read_bytes()
        header = b'P6\n1280 720\n255\n'
        assert data.startswith(header) and len(data) == int(marker['image_bytes']) == 2764816
        assert marker['image_written'] == '1' and marker['buffer'] == joined[0]['buffer']
        fnv = 1469598103934665603
        for byte in data[len(header):]: fnv = ((fnv ^ byte) * 1099511628211) & 0xffffffffffffffff
        assert f'{fnv:016x}' == marker['image_hash']
        checked[str(ppm)] = hashlib.sha256(data).hexdigest()
        images.append(dict(ordinal=ordinal, path=str(ppm), marker=marker, capture=joined[0], render_pass=render[0]))

    engine = records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')
    work = {r['frame']: r for r in records(tty, 'OPENMW_PS3_WP1336_RENDER_WORK')}
    windows = {}
    if len(images) == 3:
        a, b, c = [int(row['capture']['frame']) for row in images]
        intervals = {'world_before': (a - 28, a - 4), 'scheduled_menu': (a + 12, b - 4),
            'world_after': (b + 12, c - 4)}
        for label, (start, end) in intervals.items():
            rows = [row for row in engine if start <= int(row['frame']) <= end
                and row.get('monotonic') == '1' and row.get('caught_exception') == '0'
                and row['frame'] in work and work[row['frame']].get('valid') == '1']
            fields = {}
            for key in ('total_us', 'gui_us', 'update_us', 'rendering_us', 'world_us'):
                values = [int(row[key]) for row in rows]
                if values: fields[key] = dict(median=statistics.median(values), mean=statistics.mean(values))
            for key in ('ui_submit_us', 'ui_submit_calls', 'world_callback_us', 'geometry_ensure_us', 'texture_ensure_us', 'idle_wait_us'):
                values = [int(work[row['frame']][key]) for row in rows]
                if values: fields[key] = dict(median=statistics.median(values), mean=statistics.mean(values))
            windows[label] = dict(first_frame=start, last_frame=end, samples=len(rows), statistics=fields)
    report = dict(work_package='WP-1355', evidence=str(evidence), eboot_sha256=base['eboot_sha256'],
        elapsed_seconds=base['elapsed_seconds'], original_base_passed=base['passed'],
        fatal_lines=base['fatal_lines'], cell_enomem_lines=base['cell_enomem_lines'],
        external_actions=actions, images=images, scheduled_frame_windows=windows,
        engine_samples=len(engine), ui_failures=[line for line in tty.splitlines()
            if any(word in line for word in ('UI_STAGING_OOM', 'UI_REJECT', 'UI_FAILURE'))],
        legacy_map_copies=records(tty, 'OPENMW_PS3_WP1342_GLOBAL_MAP_COPY'),
        process_survived=base['process_alive_after_grace'], restored_and_audited=True,
        framebuffer_inspected=False, map_rendering_accepted=False, menu_performance_fixed=False,
        local_map_fixed=False, physical_ps3_evidence=False, production_baseline_promoted=False,
        checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('checked_files_sha256', 'images', 'legacy_map_copies')}))


if __name__ == '__main__': main()
