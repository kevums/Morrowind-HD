"""Freeze the private tutorial stage and every observation entry point before launch."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    paths={
        'tools/prepare_tutorial_runtime_wp1387.py','tools/derive_tutorial_observation_wp1387.py',
        'tools/freeze_tutorial_observation_wp1387.py','reports/input/wp1387-observation-tool-derivation.json',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/capture_rpcs3_printwindow_wp1370.py','tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/write_ps3_pregame_display_record_wp1209.py',
        'tools/analyze_ps3_stereo_ppm.py','tools/assess_map_menu_wp1355.py',
        'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json',
        'reports/input/wp1386-tutorial-isolation-v1.json','reports/input/wp1386-tutorial-candidate-summary-v1.json',
        'artifacts/diagnostics/wp1386-tutorial-prompts-isolated-nativepack-v1/boot-isolation.json',
        'artifacts/diagnostics/wp1387-tutorial-payload-v1/result.json',
        'artifacts/diagnostics/wp1387-tutorial-payload-v1/PAYLOAD-SHA256SUMS',
        'artifacts/diagnostics/wp1387-tutorial-payload-v1/stage/USRDIR/EBOOT.BIN',
    }
    report=json.loads((ROOT/'reports/input/wp1387-observation-tool-derivation.json').read_bytes())
    assert report['passed'] and report['generated_tools_reconstructed']==5
    for row in report['derivations']:
        for key in ('source','output'):
            p=ROOT/row[key]; assert hashlib.sha256(p.read_bytes()).hexdigest()==row[key+'_sha256']
            paths.add(row[key])
    values={str(ROOT/name):hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in sorted(paths)}
    output=ROOT/'reports/input/wp1387-tutorial-runtime-inputs-v1.json'
    with output.open('xb') as stream: stream.write((json.dumps(values,indent=2)+'\n').encode())
    print('WP1387_INPUTS_FROZEN files='+str(len(values)))


if __name__=='__main__': main()
