"""Freeze a menu-driven first-interior observation of the delivered WP1410 executable."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked, derivations, outputs = {}, [], []

    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        value = hashlib.sha256(raw).hexdigest()
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return raw

    def load(path): return json.loads(read(path))

    seal = load(ROOT/'reports/input/wp1410-completion-v1.json')
    assert seal['package_created'] and seal['all_owned_sessions_closed']
    for path, value in seal['checked_files_sha256'].items(): read(path, value)
    assert seal['eboot_sha256'] == '06057e3da9788f30a7751c6acb5eff7e39fe9b43e5882c11919833d6234fc0ee'

    def derive(source, target, edits):
        text = read(ROOT/source).decode().replace('\r\n', '\n')
        changes = []
        for old, new in edits:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))
        path = ROOT/target
        assert not path.exists()
        if path.suffix == '.py': ast.parse(text)
        outputs.append((path, text.encode()))
        derivations.append(dict(source=source, source_sha256=checked[str(ROOT/source)],
            output=target, output_sha256=hashlib.sha256(text.encode()).hexdigest(), changes=changes))

    schedule = [dict(at_seconds=90, kind='button', button='a', duration_ms=2000),
        dict(at_seconds=540, kind='capture'), dict(at_seconds=600, kind='finish')]
    schedule_path = ROOT/'tests/fixtures/wp1411-new-game-loader-sequence.json'
    assert not schedule_path.exists()
    outputs.append((schedule_path, (json.dumps(schedule, indent=2)+'\n').encode()))
    source = read(ROOT/'scripts/wp1407-timed-ui-pad-stereo.py').decode().replace('\r\n', '\n')
    old_schedule = source[source.index('    assert schedule == ['):source.index('    root = Path')]
    new_schedule = '    assert schedule == '+repr(schedule)+'\n'
    derive('scripts/wp1407-timed-ui-pad-stereo.py', 'scripts/wp1411-new-game-pad.py', [
        (old_schedule, new_schedule), ('WP1407', 'WP1411'),
        ('XUSB_GAMEPAD_B', 'XUSB_GAMEPAD_A'),
        ('Run a fixed menu sequence from host launch time, without reading guest evidence.',
         'Select ordinary New Game once, then capture the loader outcome without guest reads.')])
    template = read(ROOT/'scripts/run-controller-new-game-rpcs3-wp1385.ps1').decode().replace('\r\n', '\n')
    argument_line = next(line for line in template.splitlines() if '$helperArguments +=' in line)
    new_arguments = argument_line + "\n    $helperArguments += @('--host-identity', ('\"{0}\"' -f (Join-Path $EvidenceDirectory 'host-runtime-pid.json')), '--schedule', ('\"{0}\"' -f (Join-Path $root 'tests/fixtures/wp1411-new-game-loader-sequence.json')))"
    name_checks = "    ordinary_name_committed = $tty -match 'WP1054_CHARGEN schema=1 stage=name_committed bytes=1'\n    name_stage_advanced = $tty -match 'WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=1'\n"
    # This observation ends at the first-interior/name prompt. It sends no name,
    # movement or chargen automation, and keeps its scope explicit in the result.
    cell_read = "$cellTracePath = Join-Path $EvidenceDirectory 'openmw_ps3_w1402_cell_load_trace.txt'\n$cellTrace = if (Test-Path -LiteralPath $cellTracePath) { [IO.File]::ReadAllText($cellTracePath) } else { '' }\n"
    derive('scripts/run-controller-new-game-rpcs3-wp1385.ps1', 'scripts/run-new-game-loader-rpcs3-wp1411.ps1', [
        (argument_line, new_arguments),
        ('prepare_boot_selection_wp1383.py', 'prepare_uniform_candidate_selection_wp1408.py'),
        ('1383', '1408'), ('1385', '1411'),
        ('(1372|1374|1375|1408)', '(1372|1374|1375|1402|1408)'),
        ('[ValidateRange(600,1200)][int] $ObservationSeconds = 900', '[ValidateRange(660,1200)][int] $ObservationSeconds = 660'),
        ('wp1373-vgamepad-ui.py', 'wp1411-new-game-pad.py'),
        ('WP1373_VGAMEPAD_READY', 'WP1411_TIMED_PAD_READY'),
        ('WP1373_VGAMEPAD_DONE bootstrap=0 commands=7 captured=1 finished=1',
         'WP1411_TIMED_PAD_DONE commands=3 finished=1 guest_reads=0'),
        (name_checks, ''),
        ('$checks = [ordered]@{', cell_read+'$checks = [ordered]@{'),
        ("    new_game_trace_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1375_new_game_trace.txt')",
         "    new_game_trace_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1375_new_game_trace.txt')\n    cell_load_trace_collected = Test-Path -LiteralPath $cellTracePath\n    interior_body_completed = $cellTrace -match ' stage=interior_body_complete '\n    interior_scope_exited = $cellTrace -match ' stage=interior_scope_exit '"),
        ('wp1411-new-game-result.json', 'wp1411-new-game-loader-result.json'),
        ('movement_requested=$false; interactive_commands=$true;',
         'movement_requested=$false; name_input_requested=$false; interactive_commands=$false; timed_commands=$true;')])
    derive('scripts/close-weapon-observation-wp1409.ps1', 'scripts/close-new-game-loader-wp1411.ps1', [
        ('WP-1409', 'WP-1411'), ('wp1409-weapon-pad', 'wp1411-new-game-pad'),
        ('WP1409_WEAPON_CLOSED', 'WP1411_LOADER_CLOSED')])
    for path, data in outputs: path.write_bytes(data); read(path)
    for name in ('scripts/run-game-shell-rpcs3-wp1370.ps1', 'scripts/invoke-shared-rpcs3.ps1',
                 'scripts/rpcs3-process-guard.ps1', 'tools/prepare_uniform_candidate_selection_wp1408.py',
                 'tools/prepare_rpcs3_virtual_pad_profile.py', 'tools/assess_new_game_progress_wp1375.py',
                 'platform/ps3/world/CellLoadTrace.hpp'):
        read(ROOT/name)
    read(__file__)
    report = ROOT/'reports/input/wp1411-loader-derivation-v1.json'
    frozen = ROOT/'reports/input/wp1411-loader-inputs-v1.json'
    assert not report.exists() and not frozen.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1411', derivations=derivations,
        unchanged_hardware_payload='artifacts/diagnostics/wp1410-renderer-update-hardware-v1',
        native_rebuilt=False, movement_requested=False, name_input_requested=False,
        observation_scope='Ordinary menu activation through first interior; full character creation not claimed.'), indent=2)+'\n').encode())
    read(report)
    frozen.write_bytes((json.dumps(checked, indent=2)+'\n').encode())
    print(f'WP1411_LOADER_READY derived=3 inputs={len(checked)} native_rebuild=0')


if __name__ == '__main__': main()
