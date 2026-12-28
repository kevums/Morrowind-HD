#!/usr/bin/env python3
"""Review preview diagnostics only after the shared CLOSED framebuffer audit."""
import argparse
import hashlib
import json
from pathlib import Path

from assess_map_menu_wp1355 import records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assessment', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-audit', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assessment = json.loads(args.assessment.read_bytes())
    assert assessment['restored_and_audited']
    native_audit = json.loads(args.native_audit.read_bytes())
    assert native_audit['verification_passed'] and native_audit['work_package'] == 'WP-1368'
    assert native_audit['eboot_sha256'] == assessment['eboot_sha256']
    for name, expected in assessment['checked_files_sha256'].items():
        assert digest(Path(name)) == expected, name
    evidence = Path(assessment['evidence'])
    tty = (evidence / 'TTY.log').read_text(encoding='utf-8-sig')
    previews = records(tty, 'OPENMW_PS3_PREVIEW_CAPTURE')
    rejects = records(tty, 'OPENMW_PS3_PREVIEW_SHADER_REJECT')
    local = records(tty, 'OPENMW_PS3_LOCAL_MAP_CAPTURE')
    ui_exceptions = [line for line in tty.splitlines() if 'Native UI packet rejected' in line]
    checks = dict(
        process_survived=assessment['process_survived'],
        three_native_captures=len(assessment['images']) == 3,
        preview_capture_observed=bool(previews),
        preview_publication_observed=any(r['published'] == '1' for r in previews),
        all_observed_previews_published=bool(previews) and all(r['published'] == '1' for r in previews),
        attempts_bounded=bool(previews) and all(1 <= int(r['attempt']) <= 3 for r in previews),
        no_preview_shader_rejections=not rejects,
        local_maps_still_publish=bool(local) and all(r['published'] == '1' for r in local),
        no_fatal_or_enomem=not assessment['fatal_lines'] and not assessment['cell_enomem_lines'],
        no_ui_failure=not assessment['ui_failures'] and not ui_exceptions)
    report = dict(work_package='WP-1368', closed_and_audited=True,
        eboot_sha256=assessment['eboot_sha256'], elapsed_seconds=assessment['elapsed_seconds'],
        preview_captures=previews, preview_shader_rejections=rejects, local_captures=local,
        native_ui_exceptions=ui_exceptions,
        checks=checks, scoped_log_checks_passed=all(checks.values()),
        framebuffer_inspected=False, native_preview_rendering_accepted=False,
        race_selection_accepted=False, physical_ps3_evidence=False,
        production_baseline_promoted=False, hardware_package_promoted=False,
        checked_files_sha256={str(args.assessment.resolve()): digest(args.assessment),
            str(args.native_audit.resolve()): digest(args.native_audit),
            str(Path(__file__).resolve()): digest(Path(__file__))})
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'checks': checks, 'preview_attempts': len(previews),
        'shader_rejections': len(rejects), 'rejected_programs': sorted({r['sha'] for r in rejects})}))


if __name__ == '__main__':
    main()
