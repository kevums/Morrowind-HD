#!/usr/bin/env python3
"""Attribute costs in accepted CLOSED WP1368 evidence without claiming hardware FPS."""
import hashlib
import json
from pathlib import Path
import statistics

from assess_map_menu_wp1355 import records

ROOT = Path(__file__).resolve().parents[1]

def main():
    checked = {}
    def read(path):
        path = (ROOT / path).resolve(strict=True)
        data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data
    evidence = Path('reports/runtime/wp1368-opaque-preview-rpcs3-0002')
    visual = json.loads(read('reports/renderer/wp1368-opaque-preview-visual-review-v2.json'))
    assert visual['closed_and_audited'] and visual['inventory_open_close_recovery_accepted']
    payload = json.loads(read(evidence / 'post-run-payload-audit.json'))
    assert payload['passed']
    tty = read(evidence / 'TTY.log').decode('utf-8-sig')
    base = json.loads(read(evidence / 'result.json'))
    assert base['ppu_decoder'] == 'Interpreter (static)'
    assert base['eboot_sha256'] == visual['eboot_sha256']
    work = records(tty, 'OPENMW_PS3_WP1336_RENDER_WORK')
    engine = {r['frame']: r for r in records(tty, 'OPENMW_PS3_WP1335_ENGINE_PHASE')}
    cache = {r['frame']: r for r in records(tty, 'OPENMW_PS3_WP1357_UI_CACHE')}
    menu = [r for r in work if int(r['ui_submit_calls']) > 500]
    assert len(menu) == 64 and len(work) == 256
    first, last = int(menu[0]['frame']), int(menu[-1]['frame'])
    groups = [('before_inventory', [r for r in work if int(r['frame']) < first], 12),
              ('inventory_open', menu, 3),
              ('after_inventory', [r for r in work if int(r['frame']) > last], 3)]
    summaries = {}
    for name, rows, skip in groups:
        rr = rows[skip:]
        assert rr and all(r['valid'] == '1' for r in rr)
        ee = [engine[r['frame']] for r in rr]
        cc = [cache[r['frame']] for r in rr if r['frame'] in cache]
        assert cc
        summaries[name] = dict(samples=len(rr), skipped_transition_samples=skip,
            median_engine_us={k: statistics.median(int(r[k]) for r in ee) for k in
                ('total_us','rendering_us','physics_us','gui_us','input_us','lua_sync_us')},
            median_render_us={k: statistics.median(int(r[k]) for r in rr) for k in
                ('world_callback_us','shader_dispatch_us','resource_emit_us','ui_submit_us','idle_wait_us')},
            median_ui_cache={k: statistics.median(int(r[k]) for r in cc) for k in
                ('batches','geometry_uploads','geometry_hits','capacity','texture_uploads')})
    output = ROOT / 'reports/renderer/wp1369-menu-cost-review-v1.json'
    assert not output.exists()
    result = dict(work_package='WP-1369', closed_and_audited=True, source_eboot_sha256=base['eboot_sha256'],
        decoder=base['ppu_decoder'], groups=summaries, native_preview_redraws=visual['successful_preview_redraws'],
        overlapping_render_scopes_not_additive=True, controlled_performance_comparison=False,
        hardware_fps_verified=False, continuous_preview_retry_observed=False,
        next_candidate='Review redundant native UI program/state submission before adding another cache.',
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'}, indent=2))

if __name__ == '__main__':
    main()
