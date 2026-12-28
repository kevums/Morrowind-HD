#!/usr/bin/env python3
"""Derive versioned menu-first tests without altering prior frozen evidence tools."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    outputs = {}
    sources = {}
    changes = []

    def derive(source, destination, edits):
        path = ROOT/source
        before = path.read_bytes()
        sources[source] = hashlib.sha256(before).hexdigest()
        text = before.decode().replace('\r\n', '\n')
        for old, new, count in edits:
            assert text.count(old) == count, (source, old, count, text.count(old))
            text = text.replace(old, new)
            changes.append(dict(source=source, old=old, new=new, count=count))
        target = ROOT/destination
        assert not target.exists()
        target.write_bytes(text.encode())
        outputs[destination] = hashlib.sha256(target.read_bytes()).hexdigest()

    derive('scripts/run-new-game-progress-rpcs3-wp1375.ps1', 'scripts/run-main-scene-new-game-rpcs3-wp1381.ps1', [
        ('[ValidateRange(600,660)][int] $ObservationSeconds = 600', '[ValidateRange(600,1200)][int] $ObservationSeconds = 900', 1),
        ("$profileName = 'WP1375-'", "$profileName = 'WP1381-'", 1),
        ("$native.work_package -ne 'WP-1375'", "$native.work_package -ne 'WP-1379'", 1),
        ('.w1375of', '.w1379of', 3),
        ('WP1375 external timed framebuffer capture only', 'WP1381 externally requested framebuffer capture only', 1),
        ('OPENMWPS3-W1375', 'OPENMWPS3-W1379', 2),
        ('Title or WP1375 profile', 'Title or WP1379 profile', 1),
        ('tools/prepare_boot_selection_wp1375.py', 'tools/prepare_boot_selection_wp1379.py', 1),
        ('(1372|1374|1375)', '(1372|1374|1375|1379)', 4),
        ('wp1375-vgamepad-new-game.py', 'wp1373-vgamepad-ui.py', 2),
        (", '--capture-seconds', ($ObservationSeconds - 60)", '', 1),
        ('WP1375_VGAMEPAD_READY', 'WP1373_VGAMEPAD_READY', 1),
        ('-WorkPackage WP-1375', '-WorkPackage WP-1381', 1),
        ('openmw_ps3_w1375_pregame_handoff.txt', 'openmw_ps3_w1379_pregame_handoff.txt', 1),
        ('openmw_ps3_w1375_handoff_trace.txt', 'openmw_ps3_w1379_handoff_trace.txt', 1),
        ("$tty = [IO.File]::ReadAllText", "Copy-Item -LiteralPath $commands -Destination (Join-Path $EvidenceDirectory 'commands') -Recurse\n$tty = [IO.File]::ReadAllText", 1),
        ("work_package='WP-1375'", "work_package='WP-1381'", 1),
        ("[IO.File]::ReadAllText($helperOut).Contains('WP1375_VGAMEPAD_DONE actions=5 capture=1')", "[IO.File]::ReadAllText($helperOut) -match 'WP1373_VGAMEPAD_DONE bootstrap=0 commands=7 captured=1 finished=1'", 1),
        ("[IO.File]::ReadAllText($helperOut).Contains('WP1375_NATIVE_CAPTURE_REQUEST')", "[IO.File]::ReadAllText($helperOut).Contains('\"kind\": \"capture\"')", 1),
        ("work_package='WP-1375-NEW-GAME-RPCS3'", "work_package='WP-1381-NEW-GAME-RPCS3'", 1),
        ('interactive_commands=$false', 'interactive_commands=$true', 1),
        ('wp1375-new-game-result.json', 'wp1381-new-game-result.json', 1),
    ])
    old_actions = r"""    actions = re.findall(r'WP1375_VGAMEPAD_PULSE (\S+)',helper)
    assert actions == ['cross_new_game','cross_osk_key','start_osk_accept','cross_name_confirm','cross_tutorial_dismiss']
    assert 'WP1375_VGAMEPAD_DONE actions=5 capture=1' in helper"""
    new_actions = """    assert 'WP1373_VGAMEPAD_DONE bootstrap=0 commands=7 captured=1 finished=1' in helper
    commands = []
    receipts = []
    for sequence in range(1, 8):
        raw_command = read(f'commands/{sequence:04d}.json', True)
        command = json.loads(raw_command)
        receipt = json.loads(read(f'commands/{sequence:04d}.done.json'))
        assert command['sequence'] == receipt['sequence'] == sequence
        assert command['kind'] == receipt['kind']
        assert receipt['command_sha256'] == hashlib.sha256(raw_command).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read'] and command['note']
        assert receipt['duration_ms'] == command.get('duration_ms', 0)
        commands.append(command)
        receipts.append(receipt)
    assert len(list((evidence/'commands').glob('*.json'))) == 14
    assert [c['kind'] for c in commands] == ['button']*5 + ['capture','finish']
    actions = [c['button'] for c in commands[:5]]
    assert actions == ['a','a','start','a','a']
    helper_receipts = [json.loads(line.split(' ',1)[1]) for line in helper.splitlines() if line.startswith('WP1373_COMMAND_DONE ')]
    assert receipts == helper_receipts
    assert [r['elapsed_seconds'] for r in receipts] == sorted(r['elapsed_seconds'] for r in receipts)"""
    derive('tools/assess_new_game_progress_wp1375.py', 'tools/assess_main_scene_new_game_wp1381.py', [
        ('wp1375-new-game-result.json', 'wp1381-new-game-result.json', 1),
        ("native['work_package'] == 'WP-1375'", "native['work_package'] == 'WP-1379'", 1),
        ('scripts/run-new-game-progress-rpcs3-wp1375.ps1', 'scripts/run-main-scene-new-game-rpcs3-wp1381.ps1', 1),
        ('scripts/wp1375-vgamepad-new-game.py', 'scripts/wp1373-vgamepad-ui.py', 1),
        (old_actions, new_actions, 1),
        ("work_package='WP-1375'", "work_package='WP-1381'", 1),
        ('controller_actions=actions,', 'controller_actions=actions,controller_commands=commands,controller_receipts=receipts,', 1),
    ])
    path = ROOT/'reports/input/wp1381-new-game-tool-derivation.json'
    assert not path.exists()
    path.write_bytes((json.dumps(dict(sources_sha256=sources, outputs_sha256=outputs, replacements=changes), indent=2)+'\n').encode())
    print('WP1381_TOOL_DERIVATION_PASS outputs=2')


if __name__ == '__main__':
    main()
