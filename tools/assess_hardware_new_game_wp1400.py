"""Freeze and assess the user-supplied WP1400 Loading Area hang logs.

This verifies evidence consistency, not runtime success or a root cause.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/hardware/wp1400-new-game-loading-stall-0001'
NAMES = (
    'openmw_ps3_w1400_rsx_init_trace.txt', 'openmw_ps3_w1400_rsx_sink.txt',
    'openmw_ps3_w1372_rsx_wait_trace.txt', 'openmw_ps3_w1374_gpu_progress.txt',
    'openmw_ps3_w1400_sdl_initialization_trace.txt', 'openmw_ps3_w1400_startup_trace.txt',
    'openmw_ps3_w1400_video_confirmation_trace.txt', 'openmw_ps3_w1400_video_transition_trace.txt',
    'openmw_ps3_wp500_input_consumer.txt', 'openmw_ps3_wp948_sdl_video_trace.txt',
    'openmw_ps3_wp1168_ui_resource.txt', 'openmw_ps3_wp1400_installed_runtime_root.txt',
    'openmw_ps3_w1375_new_game_trace.txt', 'openmw-wp1159.log',
    'openmw_ps3_w1400_engine_constructor_trace.txt', 'openmw_ps3_w1400_entry.txt',
    'openmw_ps3_w1400_frame_lifecycle.txt', 'openmw_ps3_w1400_handoff_trace.txt',
    'openmw_ps3_w1400_pregame_handoff.txt',
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    assert not path.exists(), str(path)
    path.write_bytes((json.dumps(data, indent=2)+'\n').encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receive-from', type=Path)
    args = parser.parse_args()
    receipt_path = OUT/'received-files.json'
    if args.receive_from:
        assert not receipt_path.exists() and not (OUT/'logs').exists()
        # Read the entire explicit batch before writing any preserved copy.
        incoming = [(name, (args.receive_from/name).read_bytes()) for name in NAMES]
        (OUT/'logs').mkdir()
        receipt = []
        for name, data in incoming:
            (OUT/'logs'/name).write_bytes(data)
            receipt.append(dict(name=name, bytes=len(data), sha256=digest(data),
                                source=str(args.receive_from/name)))
        write_json(receipt_path, dict(received_utc=datetime.now(timezone.utc).isoformat(),
            user_description='WP1400 New Game Loading Area; ten-minute wait and console freeze',
            physical_ps3_user_report=True, console_executable_identity_independently_verified=False,
            files=receipt))
    checked = {}

    def read(path, expected=None):
        data = path.read_bytes()
        value = digest(data)
        assert expected is None or value == expected, str(path)
        checked[path.relative_to(ROOT).as_posix()] = value
        return data

    receipt = json.loads(read(receipt_path))
    assert [row['name'] for row in receipt['files']] == list(NAMES)
    text = {}
    for row in receipt['files']:
        data = read(OUT/'logs'/row['name'], row['sha256'])
        assert len(data) == row['bytes']
        text[row['name']] = data.decode('utf-8-sig')

    def records(name, prefix):
        lines = [line for line in text[name].splitlines() if line.strip()]
        assert all(line.startswith(prefix+' ') for line in lines), name
        return [dict(re.findall(r'(\w+)=([^ ]+)', line)) for line in lines]

    stages_source = read(ROOT/'tools/assess_new_game_progress_wp1375.py').decode('utf-8-sig')
    assignment = next(node for node in ast.parse(stages_source).body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == 'STAGES' for target in node.targets))
    expected_stages = ast.literal_eval(assignment.value)
    progress = records('openmw_ps3_w1375_new_game_trace.txt', 'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert len(progress) == 25
    assert [row['stage'] for row in progress] == expected_stages[:25]
    assert [int(row['sequence']) for row in progress] == list(range(1, 26))
    times = [int(row['sampled_us']) for row in progress]
    assert times == sorted(times)
    init = records('openmw_ps3_w1400_rsx_init_trace.txt', 'OPENMW_PS3_RSX_INIT_STAGE')
    assert len(init) == 27 and init[-1]['stage'] == 'initialize' and init[-1]['phase'] == 'complete'
    assert init[-1]['value'] == '1'
    assert all(row['display_profile'] == row['stereo_mode'] == '0' for row in init)
    gpu = records('openmw_ps3_w1374_gpu_progress.txt', 'OPENMW_PS3_FIRST_FRAME_GPU')
    assert gpu[-1]['event'] == 'flip_complete'
    assert gpu[-1]['queued_value'] == gpu[-1]['command_observed'] == gpu[-1]['backend_observed'] == '1340'
    waits = records('openmw_ps3_w1372_rsx_wait_trace.txt', 'OPENMW_PS3_RSX_WAIT')
    assert len(waits) == 11 and [int(row['sequence']) for row in waits] == list(range(1, 12))
    assert not any(row['phase'] in ('stalled', 'resumed') for row in waits)
    handoff = records('openmw_ps3_w1400_handoff_trace.txt', 'OPENMW_PS3_HANDOFF_STAGE')
    handoff_batches = sum(row['sequence'] == '1' for row in handoff)
    assert handoff_batches == 2 and handoff[-1]['sequence'] == '32'
    engine = text['openmw-wp1159.log']
    assert engine.splitlines()[-1] == '[01:03:18.898 I] Loading cell Imperial Prison Ship'
    assert '[01:02:23.564 W] OPENMW_PS3_MENU_ACTION schema=1 phase=click name=newgame' in engine
    assert '[01:02:23.694 I] Starting a new game' in engine
    assert not re.search(r'bad_alloc|ENOMEM|out of memory|fatal|segmentation fault', engine, re.I)
    assert all('Loading content file '+name in engine for name in ('Morrowind.esm', 'Tribunal.esm', 'Bloodmoon.esm'))
    source_paths = {
        'artifacts/diagnostics/wp1388-scene-clear-source-v1/candidate/apps/openmw/mwworld/scene.cpp':
            '99852e110a2a2b906404a9f03d701a74a77d523030ba6f617a992da33fc90dc2',
        'artifacts/diagnostics/wp1375-new-game-source-v2/candidate/apps/openmw/mwworld/worldimp.cpp':
            '74719571b0e31ae9c1fc243982131750bbf316fab97f3b60bbebc2262b0481ae',
        'artifacts/diagnostics/wp1398-save-preview-lifetime-source-v1/candidate/platform/ps3/rsx/RsxRenderDevice.cpp':
            '54fa9fffc75be51694a5aec682d86092d772cee4c9840a59ad37b09ffaaa1330',
    }
    for name, value in source_paths.items():
        read(ROOT/name, value)
    native = json.loads(read(ROOT/'artifacts/diagnostics/wp1400-menu-focus-nativepack-v1/candidate-identity.json',
        'd585e8ccdeae4de43c0843655adc7a361f752197ccd1f3e1605cc153f06d173d'))
    scene_unit = next(row for row in native['units'] if row['target'].endswith('/mwworld/scene.cpp.obj'))
    assert not any('OPENMW_PS3_HEAVY_CELL_TELEMETRY' in arg for arg in scene_unit['compile_command'])
    read(OUT/'observation.json')
    read(Path(__file__).resolve())
    report = dict(evidence_consistency_verified=True, guest_files_received=19,
        display_profile=0, stereo_mode=0, mode='720p mono', renderer_initialization_complete=True,
        gpu_first_flip_complete=True, gpu_last_record=gpu[-1],
        rsx_wait_records=len(waits), recorded_rsx_stalls=0, wait_trace_limit=64,
        wait_trace_limit_reached=False, gpu_problem_ruled_out=False,
        new_game_records=25, last_new_game_record=progress[-1],
        last_engine_line=engine.splitlines()[-1],
        new_game_click_to_cell_log_seconds=55.334,
        initial_cell_completion_recorded=False, intro_video_entry_recorded=False,
        ordinary_new_game_completion_recorded=False, explicit_oom_or_fatal_recorded=False,
        resource_exhaustion_ruled_out=False, ship_loader_exact_substage_known=False,
        per_object_telemetry_compiled_in=False,
        appended_handoff_batches=handoff_batches, unique_run_identifier_available=False,
        pending_new_game_wait_and_engine_log_requests_fulfilled=True,
        root_cause_proven=False, native_code_changed=False, hardware_package_changed=False,
        hardware_freeze_resolved=False,
        limitations=[
            'Received as one user-labelled attempt; append-only startup/handoff files contain two batches.',
            'A first-flip completion only establishes initial presentation, not later loading frames.',
            'No recorded wait stall does not exclude a driver call that never returns, process failure, or lost writes.',
            'The startup-script bracket includes synchronous scene loading; it does not prove a script defect.',
            'Last saved records may precede the actual failure after a hard freeze.',
        ], checked_files_sha256=checked)
    write_json(OUT/'assessment.json', report)
    print(json.dumps({key: value for key, value in report.items() if key != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
