"""Observe repeated real door transitions on the exact rejected WP1430 image."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    generated = []
    def write(source, target, transform):
        src, dst = ROOT/source, ROOT/target
        assert not dst.exists(), dst
        original = src.read_text()
        result = transform(original)
        assert result != original
        dst.write_bytes(result.encode())
        generated.append(dict(source=source, target=target,
            source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            target_sha256=hashlib.sha256(dst.read_bytes()).hexdigest()))
    def runner(text):
        text = text.replace('1429', '1430')
        text = text.replace('prepare_epa_heap_selection_wp1430.py', 'prepare_transition_selection_wp1431.py')
        text = text.replace('[ValidateRange(240,1200)]', '[ValidateRange(240,3600)]')
        text = text.replace('wp1430-exterior-pad.py', 'wp1390-vgamepad-ui.py')
        lines = text.splitlines(keepends=True)
        text = ''.join(line for line in lines if "$helperArguments += @('--host-identity'" not in line)
        text = text.replace('WP1430_TIMED_PAD_READY', 'WP1390_VGAMEPAD_READY')
        text = text.replace('WP1430_TIMED_PAD_DONE commands=7 finished=1 guest_reads=0',
            'WP1390_VGAMEPAD_DONE bootstrap=0 commands=[0-9]+ captured=1 finished=1')
        text = text.replace("work_package='WP-1430-EXTERIOR-BASELINE-RPCS3'", "work_package='WP-1431-TRANSITION-REPRODUCTION'")
        text = text.replace('movement_requested=$false; name_input_requested=$false; interactive_commands=$false; timed_commands=$true;',
            'movement_requested=$true; name_input_requested=$false; interactive_commands=$true; timed_commands=$false;')
        text = text.replace('wp1430-exterior-baseline-result.json', 'wp1431-transition-result.json')
        return text
    write('scripts/run-exterior-baseline-rpcs3-wp1430.ps1',
        'scripts/run-transition-reproduction-rpcs3-wp1431.ps1', runner)
    write('tools/prepare_epa_heap_selection_wp1429.py',
        'tools/prepare_transition_selection_wp1431.py', lambda s:s.replace('W1429','W1430'))
    def invocation(text):
        return (text.replace('wp1430-exterior-baseline-session-v1.out', 'wp1431-transition-session-v1.out')
            .replace('WP1430 owner exterior save on unchanged WP1429', 'WP1431 actual repeated door transitions on WP1430')
            .replace('run-exterior-baseline-rpcs3-wp1430.ps1', 'run-transition-reproduction-rpcs3-wp1431.ps1')
            .replace('wp1429-epa-heap', 'wp1430-exterior-recovery')
            .replace('wp1430-exterior-baseline-0001', 'wp1431-transition-reproduction-0001')
            .replace('-ObservationSeconds 390', '-ObservationSeconds 3600')
            .replace('WP1429 observation', 'WP1431 observation'))
    write('scripts/invoke-exterior-baseline-wp1430.ps1',
        'scripts/invoke-transition-reproduction-wp1431.ps1', invocation)
    result = dict(work_package='WP-1431', base_hardware='WP1430 v2.61',
        user_requested_emulator_test=True, repeated_transitions_required=True,
        generated=generated, engine_changed=False, package_created=False)
    (ROOT/'reports/input/wp1431-transition-inputs-v1.json').write_bytes(
        (json.dumps(result, indent=2)+'\n').encode())
    print('WP1431_TRANSITION_REPRODUCTION_READY')

if __name__ == '__main__':
    main()
