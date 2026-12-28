#!/usr/bin/env python3
"""Preserve the distinction between two user-labelled physical PS3 failures."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path):
    return [dict(field.split('=', 1) for field in line.split()[1:] if '=' in field)
            for line in path.read_text().splitlines() if line.strip()]


def main():
    checked = {}
    source = ROOT / 'artifacts/diagnostics/wp1372-rsx-wait-source-v1/candidate/platform/ps3/rsx/RsxRenderDevice.cpp'
    assert digest(source) == '606e77946792fcf620242082ef5e3c658eeed0ed5ce6c541b6155cf543fb4ea8'
    checked[str(source.relative_to(ROOT))] = digest(source)
    assert '''            waitForFlip();
            compositeSequentialEyeTarget(1);''' in source.read_text()
    bundles = {}
    for name in ('new-game', 'sequential'):
        directory = ROOT / f'reports/hardware/wp1374-{name}-v243-0001'
        manifest_path = directory / 'received-files.json'
        manifest = json.loads(manifest_path.read_bytes())
        checked[str(manifest_path.relative_to(ROOT))] = digest(manifest_path)
        assert manifest['physical_ps3_user_report']
        assert not manifest['console_executable_identity_independently_verified']
        for row in manifest['files']:
            path = directory / row['name']
            assert path.stat().st_size == row['bytes']
            assert digest(path) == row['sha256'], path
            checked[str(path.relative_to(ROOT))] = row['sha256']
        def read(suffix):
            return records(directory / f'openmw_ps3_w1372_{suffix}.txt')
        waits, init = read('rsx_wait_trace'), read('rsx_init_trace')
        handoff = read('handoff_trace')
        assert [int(row['sequence']) for row in waits] == list(range(1, len(waits) + 1))
        assert init[-1]['stage'] == 'initialize' and init[-1]['phase'] == 'complete'
        assert init[-1]['value'] == '1'
        assert handoff[-1] == dict(schema='1', sequence='32', value='1')
        bundles[name] = dict(
            received_files=len(manifest['files']),
            user_description=manifest['user_description'],
            display_profile=int(init[-1]['display_profile']),
            stereo_mode=int(init[-1]['stereo_mode']),
            initialization_checkpoints=len(init),
            initialization_completed=True,
            handoff_begin_return_succeeded=True,
            handoff_appended_runs=sum(row['sequence'] == '1' for row in handoff),
            video_confirmation=read('video_confirmation_trace')[-1],
            wait_records=len(waits),
            wait_tail=waits[-1],
            stalled=[row for row in waits if row['phase'] == 'stalled'],
            resumed=[row for row in waits if row['phase'] == 'resumed'],
            console_executable_identity_independently_verified=False)
    mono, sequential = bundles['new-game'], bundles['sequential']
    assert (mono['display_profile'], mono['stereo_mode']) == (0, 0)
    assert (sequential['display_profile'], sequential['stereo_mode']) == (3, 2)
    assert mono['received_files'] == 12 and sequential['received_files'] == 11
    assert not mono['stalled'] and not mono['resumed']
    assert len(sequential['stalled']) == 1 and not sequential['resumed']
    stall = sequential['stalled'][0]
    assert stall == sequential['wait_tail']
    assert all(stall[k] == v for k, v in dict(kind='flip', expected='0', observed='1',
        buffer='1', frames_presented='0', frame_begins='3', initialized='1').items())
    assert int(stall['sampled_elapsed_us']) >= 2000000
    assert mono['video_confirmation'] == sequential['video_confirmation']
    checked[str(Path(__file__).resolve().relative_to(ROOT))] = digest(Path(__file__))
    report = dict(work_package='WP-1374', verification_passed=True, bundles=bundles,
        findings=[
            'Sequential mode completes initialization and submits/flushes its first flip.',
            'The last sequential record observes flip status 1 while waiting for 0; no resume is recorded.',
            'The pinned sequential presentFrame waits here before composing/presenting the right eye.',
            'CPU submit/flush success does not establish that preceding GPU draws completed.',
            'The same advisory video-state mismatch appears in both supplied bundles.',
            'Startup traces do not locate the separate New Game freeze.',
            'No frame-packed failure bundle was supplied in this pair.'],
        root_cause_proven=False, hardware_freeze_resolved=False,
        hardware_package_changed=False, checked_files_sha256=checked)
    output = ROOT / 'reports/hardware/wp1374-freeze-assessment.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    print('WP1374_HARDWARE_ASSESSMENT_PASS files=23 sequential_first_flip_stall=1 root_cause_proven=0')


if __name__ == '__main__':
    main()
