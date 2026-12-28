#!/usr/bin/env python3
"""Associate CLOSED native UI observations with verified map/menu capture windows."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

from assess_map_menu_wp1355 import records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-review', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    def read(path):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        checked[str(path)] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')
    review = json.loads(read(args.capture_review))
    native = json.loads(read(args.native_audit))
    assert native['verification_passed'] and native['diagnostic_only']
    assert native['eboot_sha256'] == review['eboot_sha256']
    assert review['restored_and_audited'] and review['process_survived']
    assert not review['fatal_lines'] and not review['cell_enomem_lines']
    assert len(review['images']) == 3
    for path, expected in review['checked_files_sha256'].items():
        actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        assert actual == expected, path
        checked[path] = actual
    tty = read(Path(review['evidence']) / 'TTY.log')
    cache = records(tty, 'OPENMW_PS3_WP1357_UI_CACHE')
    textures = records(tty, 'OPENMW_PS3_WP1357_UI_TEXTURE')
    quads = records(tty, 'OPENMW_PS3_WP1357_UI_QUAD')
    assert cache and textures and quads
    assert all(r['schema'] == '1' and r['valid'] == '1' for r in cache)
    assert len({(r['bridge'], r['frame']) for r in cache}) == len(cache)
    for row in cache:
        assert int(row['geometry_invalidations']) == sum(int(row[k]) for k in ('expired', 'modified', 'capacity'))
        assert int(row['geometry_uploads']) + int(row['geometry_hits']) <= int(row['batches'])
    windows = {}
    fields = ('batches', 'geometry_uploads', 'geometry_hits', 'geometry_invalidations',
        'expired', 'modified', 'capacity', 'texture_uploads', 'texture_hits')
    # This target printf emits literal "zu" for %zu. Keep the original records;
    # those two trailing byte counters are unavailable, not zero.
    byte_counters_available = all(r[k].isdigit() for r in cache for k in ('vertex_bytes', 'texture_bytes'))
    if byte_counters_available:
        fields += ('vertex_bytes', 'texture_bytes')
    for label, window in review['scheduled_frame_windows'].items():
        rows = [r for r in cache if window['first_frame'] <= int(r['frame']) <= window['last_frame']]
        if not rows:
            windows[label] = dict(first_frame=window['first_frame'], last_frame=window['last_frame'],
                samples=0, statistics={}, capacity_evictions_observed=None)
            continue
        windows[label] = dict(first_frame=window['first_frame'], last_frame=window['last_frame'], samples=len(rows),
            statistics={key: dict(median=statistics.median(int(r[key]) for r in rows),
                minimum=min(int(r[key]) for r in rows), maximum=max(int(r[key]) for r in rows)) for key in fields},
            capacity_evictions_observed=any(int(r['capacity']) > 0 for r in rows))
    assert windows['scheduled_menu']['samples'] > 0, 'Observer ended before the stable menu window'
    result = dict(work_package=native['work_package'], evidence=review['evidence'], eboot_sha256=review['eboot_sha256'],
        closed_and_audited=True, diagnostic_only=True, cache_records=cache, texture_records=textures,
        byte_counters_available=byte_counters_available,
        quad_records=quads, scheduled_frame_windows=windows,
        actual_menu_cache_churn_observed=windows['scheduled_menu']['capacity_evictions_observed'],
        menu_performance_fixed=False, map_rendering_accepted=False, local_map_fixed=False,
        physical_ps3_evidence=False, production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(work_package=native['work_package'], cache_records=len(cache), texture_records=len(textures),
        quad_records=len(quads), scheduled_frame_windows=windows), indent=2))


if __name__ == '__main__':
    main()
