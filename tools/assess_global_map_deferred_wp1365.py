#!/usr/bin/env python3
"""Collect deferred-publication evidence from an audited CLOSED map run."""
import argparse
import hashlib
import json
from pathlib import Path

from assess_map_menu_wp1355 import records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assessment', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assessment = json.loads(args.assessment.read_bytes())
    assert assessment['restored_and_audited'] and assessment['process_survived']
    for name, expected in assessment['checked_files_sha256'].items():
        assert digest(Path(name)) == expected, name
    evidence = Path(assessment['evidence'])
    tty = (evidence / 'TTY.log').read_text(encoding='utf-8-sig')
    requests = records(tty, 'OPENMW_PS3_WP1360_GLOBAL_MAP_PUBLICATION')
    drains = records(tty, 'OPENMW_PS3_WP1365_GLOBAL_MAP_DEFERRED')
    local = records(tty, 'OPENMW_PS3_LOCAL_MAP_CAPTURE')
    first_capture = tty.find('OPENMW_PS3_WP1324_LATE_READBACK ')
    first_drain = tty.find('OPENMW_PS3_WP1365_GLOBAL_MAP_DEFERRED ')
    queued = sum(r['result'] == '1' for r in requests)
    published = sum(int(r['published']) for r in drains)
    retired = {key: sum(int(r[key]) for r in drains)
               for key in ('expired', 'stale', 'failed', 'invalid')}
    checks = dict(
        three_native_captures=len(assessment['images']) == 3,
        all_observed_local_captures_published=bool(local) and all(r['published'] == '1' for r in local),
        pending_request_observed=queued > 0,
        deferred_publication_observed=published > 0,
        no_failed_requests=all(r['result'] in ('0', '1') for r in requests),
        no_retired_requests=not any(retired.values()),
        final_observed_queue_empty=bool(drains) and drains[-1]['pending'] == '0',
        publication_before_first_world_capture=0 <= first_drain < first_capture,
        no_fatal_or_enomem=not assessment['fatal_lines'] and not assessment['cell_enomem_lines'],
        no_ui_failure=not assessment['ui_failures'])
    report = dict(work_package='WP-1365', closed_and_audited=True,
        eboot_sha256=assessment['eboot_sha256'], elapsed_seconds=assessment['elapsed_seconds'],
        local_captures=local, global_requests=requests, deferred_drains=drains,
        queued_requests=queued, published_requests=published, retired_requests=retired,
        checks=checks, scoped_log_checks_passed=all(checks.values()),
        framebuffer_inspected=False, full_map_behavior_accepted=False,
        physical_ps3_evidence=False, production_baseline_promoted=False,
        hardware_package_promoted=False,
        checked_files_sha256={str(args.assessment.resolve()): digest(args.assessment)})
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': checks, 'queued': queued, 'published': published, 'retired': retired}))


if __name__ == '__main__':
    main()
