#!/usr/bin/env python3
"""Compare CLOSED offscreen UI clipping with the same global-map and capacity baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('control-review', 'candidate-review', 'control-captures', 'candidate-captures', 'control-stage', 'candidate-stage', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    def read(path):
        path = Path(path).resolve(strict=True); data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')
    before, after = [json.loads(read(p)) for p in (args.control_review, args.candidate_review)]
    captures = [json.loads(read(p)) for p in (args.control_captures, args.candidate_captures)]
    assert before['work_package'] == 'WP-1360' and after['work_package'] == 'WP-1361'
    manifests = []
    for stage in (args.control_stage, args.candidate_stage):
        identity = json.loads(read(stage / 'result.json'))
        path = stage / 'PAYLOAD-SHA256SUMS'
        content = read(path)
        assert checked[str(path.resolve())] == identity['payload_manifest_sha256']
        rows = {line.split('  ./', 1)[1]:line.split('  ./', 1)[0] for line in content.splitlines()}
        assert len(rows) == 411
        manifests.append(rows)
    assert set(manifests[0]) == set(manifests[1])
    changed = [name for name in manifests[0] if manifests[0][name] != manifests[1][name]]
    assert changed == ['USRDIR/EBOOT.BIN']
    for review, capture in zip((before, after), captures):
        assert review['closed_and_audited'] and review['diagnostic_only']
        assert review['eboot_sha256'] == capture['eboot_sha256']
        assert capture['restored_and_audited'] and capture['process_survived'] and len(capture['images']) == 3
        assert any('name=map_tab pressed=1' in a for a in capture['external_actions'])
        assert not capture['ui_failures'] and not capture['fatal_lines'] and not capture['cell_enomem_lines']
        for path, expected in review['checked_files_sha256'].items():
            h = hashlib.sha256(Path(path).read_bytes()).hexdigest()
            assert h == expected, path
            checked[path] = h
    rows = {}
    for label in ('world_before', 'scheduled_menu', 'world_after'):
        controls = [r['scheduled_frame_windows'][label] for r in (before, after)]
        assert all(r['samples'] > 0 for r in controls)
        metrics = {}
        for key in ('batches', 'geometry_uploads', 'geometry_hits', 'capacity', 'modified', 'texture_uploads'):
            values = [r['statistics'][key]['median'] for r in controls]
            metrics[key] = dict(control=values[0], candidate=values[1])
        serviced = []
        skipped = []
        for review, window in zip((before, after), controls):
            frames = [r for r in review['cache_records']
                if window['first_frame'] <= int(r['frame']) <= window['last_frame']]
            assert frames
            counts = [int(r['geometry_uploads']) + int(r['geometry_hits']) for r in frames]
            serviced.append(statistics.median(counts))
            skipped.append(statistics.median(int(r['batches']) - n for r,n in zip(frames, counts)))
        metrics['batches_reaching_geometry'] = dict(control=serviced[0], candidate=serviced[1])
        metrics['batches_skipped_before_geometry'] = dict(control=skipped[0], candidate=skipped[1])
        for key in ('ui_submit_us', 'ui_submit_calls', 'world_callback_us', 'total_us'):
            values = [r['scheduled_frame_windows'][label]['statistics'][key]['median'] for r in captures]
            metrics[key] = dict(control=values[0], candidate=values[1],
                reduction_percent=100*(values[0]-values[1])/values[0] if values[0] else None)
        rows[label] = metrics
    assert rows['scheduled_menu']['batches']['control'] == rows['scheduled_menu']['batches']['candidate']
    menu = rows['scheduled_menu']
    result = dict(work_package='WP-1361', closed_same_tab_comparison=True,
        changed_stage_payloads=changed, windows=rows,
        menu_batches_reaching_geometry_reduced=menu['batches_reaching_geometry']['candidate'] < menu['batches_reaching_geometry']['control'],
        menu_capacity_evictions_absent=menu['capacity']['candidate'] == menu['capacity']['control'] == 0,
        menu_ui_submission_time_improved=menu['ui_submit_us']['candidate'] < menu['ui_submit_us']['control'],
        physical_ps3_fps_measured=False, diagnostic_timings=True, stereo_runtime_accepted=False,
        map_rendering_accepted=False, production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
