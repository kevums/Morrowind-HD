#!/usr/bin/env python3
"""Derive a longer, externally controlled chargen observation on shipped v2.46."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    changes = []
    sources = {}
    outputs = {}

    def derive(source, destination, edits):
        raw = (ROOT/source).read_bytes()
        sources[source] = hashlib.sha256(raw).hexdigest()
        text = raw.decode().replace('\r\n', '\n')
        for old, new, count in edits:
            assert text.count(old) == count, (old, count, text.count(old))
            text = text.replace(old, new)
            changes.append(dict(source=source, old=old, new=new, count=count))
        target = ROOT/destination
        assert not target.exists()
        target.write_bytes(text.encode())
        outputs[destination] = hashlib.sha256(target.read_bytes()).hexdigest()

    derive('scripts/run-main-scene-new-game-rpcs3-wp1381.ps1', 'scripts/run-chargen-observation-rpcs3-wp1382.ps1', [
        ('[ValidateRange(600,1200)][int] $ObservationSeconds = 900', '[ValidateRange(600,3600)][int] $ObservationSeconds = 3600', 1),
        ('WP1381-', 'WP1382-', 1),
        ('WP1381 externally requested', 'WP1382 externally requested', 1),
        ('WP-1381', 'WP-1382', 3),
        ('commands=7 captured=1 finished=1', 'commands=[0-9]+ captured=1 finished=1', 1),
        ('movement_requested=$false;', "movement_requested=@(Get-ChildItem -LiteralPath $commands -Filter '*.json' | Where-Object { $_.Name -match '^[0-9]{4}\\.json$' } | ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json } | Where-Object { $_.kind -eq 'axes' -and ($_.axes[0] -ne 0 -or $_.axes[1] -ne 0) }).Count -gt 0;", 1),
        ('wp1381-new-game-result.json', 'wp1382-chargen-result.json', 1),
    ])
    derive('tools/assess_main_scene_new_game_wp1381.py', 'tools/assess_chargen_observation_wp1382.py', [
        ('wp1381-new-game-result.json', 'wp1382-chargen-result.json', 1),
        ('scripts/run-main-scene-new-game-rpcs3-wp1381.ps1', 'scripts/run-chargen-observation-rpcs3-wp1382.ps1', 1),
        ("assert 'WP1373_VGAMEPAD_DONE bootstrap=0 commands=7 captured=1 finished=1' in helper", "command_count = len(list((evidence/'commands').glob('[0-9][0-9][0-9][0-9].json')))\n    assert command_count >= 8\n    assert f'WP1373_VGAMEPAD_DONE bootstrap=0 commands={command_count} captured=1 finished=1' in helper", 1),
        ('range(1, 8)', 'range(1, command_count+1)', 1),
        ("== 14\n    assert [c['kind'] for c in commands] == ['button']*5 + ['capture','finish']", "== command_count*2\n    assert [c['kind'] for c in commands[:5]] == ['button']*5\n    assert [c['kind'] for c in commands[-2:]] == ['capture','finish']\n    assert all(c['kind'] in {'button','axes','trigger'} for c in commands[5:-2])\n    assert scoped['movement_requested'] and any(c['kind']=='axes' and any(c['axes'][:2]) for c in commands)", 1),
        ("work_package='WP-1381'", "work_package='WP-1382'", 1),
        ("    watch(__file__)\n", """    chargen = records(tty, 'OPENMW_PS3_WP1054_CHARGEN') + records(tty, 'OPENMW_PS3_WP1059_CHARGEN') + records(tty, 'OPENMW_PS3_WP1181_CHARGEN')
    observed_stages = {r.get('stage') for r in chargen}
    milestones = {name: name in observed_stages for name in (
        'race_dialog_visible', 'race_stage_advanced', 'class_choice_visible',
        'class_list_visible', 'class_committed', 'birthsign_visible',
        'birthsign_committed', 'review_visible', 'review_accepted')}
    loaded_cells = re.findall(r'Loading cell ([^\\r\\n]+)', tty)
    watch(__file__)
""", 1),
        ('name_entry_verified=True,controller_actions=actions,', 'name_entry_verified=True,chargen_records=chargen,observed_chargen_milestones=milestones,loaded_cells=loaded_cells,movement_input_requested=True,movement_visually_verified=False,controller_actions=actions,', 1),
    ])
    path = ROOT/'reports/input/wp1382-chargen-tool-derivation.json'
    assert not path.exists()
    path.write_bytes((json.dumps(dict(sources_sha256=sources, outputs_sha256=outputs, replacements=changes), indent=2)+'\n').encode())
    print('WP1382_CHARGEN_TOOLS_DERIVED outputs=2 native_changes=0')


if __name__ == '__main__':
    main()
