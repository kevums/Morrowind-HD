"""Seal the menu-first payload and its observation tools before launch."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = [
        'scripts/run-controller-new-game-rpcs3-wp1385.ps1',
        'tools/assess_controller_new_game_wp1385.py','tools/derive_controller_new_game_wp1385.py',
        'reports/input/wp1385-new-game-tool-derivation.json','tools/prepare_controller_hardware_wp1385.py',
        'tools/freeze_controller_hardware_wp1385.py','config/param-openmw-wp1385-controller.xml',
        'scripts/wp1373-vgamepad-ui.py','scripts/run-game-shell-rpcs3-wp1370.ps1',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/capture_rpcs3_printwindow_wp1370.py','tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/prepare_boot_selection_wp1383.py',
        'tools/write_ps3_pregame_display_record_wp1209.py','tools/analyze_ps3_stereo_ppm.py',
        'tools/assess_map_menu_wp1355.py','reports/renderer/wp1383-controller-release-native-audit-v1.json',
        'reports/input/wp1383-controller-release-isolation-v1.json',
        'reports/input/wp1384-controller-comparison-v1.json',
        'artifacts/diagnostics/wp1383-controller-release-isolated-nativepack-v1/boot-isolation.json',
        'artifacts/diagnostics/wp1385-controller-hardware-v1/result.json',
        'artifacts/diagnostics/wp1385-controller-hardware-v1/PAYLOAD-SHA256SUMS',
    ]
    derivation = json.loads((ROOT/'reports/input/wp1385-new-game-tool-derivation.json').read_bytes())
    for group in ['sources_sha256','outputs_sha256']:
        for name, sha in derivation[group].items():
            assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == sha
    values = {str(ROOT/name):hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}
    target = ROOT/'reports/input/wp1385-new-game-inputs-v1.json'
    with target.open('xb') as stream:
        stream.write((json.dumps(values,indent=2)+'\n').encode())
    print('WP1385_INPUT_FREEZE_PASS files='+str(len(values)))


if __name__ == '__main__':
    main()
