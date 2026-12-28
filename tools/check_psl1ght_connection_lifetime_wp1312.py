#!/usr/bin/env python3
"""Compile original and patched driver topology against mocked pad/event APIs.

The extracted production functions execute unchanged. This isolates ID lifetime;
it does not compile SDL core or emulate physical disconnect/timeout behavior.
"""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/sdl2-psl1ght-wp1054-source-v2')
REL = Path('src/joystick/psl1ght/SDL_sysjoystick.c')
EXPECTED = '2a76194e18f69d376a303dfe620f29d1b1e1bacd99e45031e10140cba474446f'


def function(text, return_type, name):
    start = text.index(return_type + '\n' + name + '(')
    opening = text.index('{', start)
    # These two getter/cleanup functions have no nested compound statements.
    return text[start:text.index('}', opening) + 1]


def run_case(source, directory):
    text = source.read_text()
    prefix = text[text.index('typedef struct SDL_PSL1GHT_JoyData'):
                  text.index('/* Function to get the device-dependent name')]
    topology = prefix + '\n' + function(text, 'SDL_JoystickID', 'SDL_SYS_JoystickGetDeviceInstanceID')
    topology += '\n' + function(text, 'void', 'SDL_SYS_JoystickQuit')
    (directory / 'driver_topology.c').write_text(topology)
    executable = directory / 'lifetime-test'
    subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                    '-I' + str(directory), str(ROOT / 'tests/input/psl1ght_connection_lifetime_wp1312.c'),
                    '-o', str(executable)], check=True)
    run = subprocess.run([str(executable)], capture_output=True, text=True)
    cases = dict((name, passed == '1') for name, passed in re.findall(r'case=(\S+) passed=([01])', run.stdout))
    if len(cases) != 8 or run.returncode not in (0, 1):
        raise RuntimeError('Incomplete test output: ' + run.stdout + run.stderr)
    return {'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'exit_code': run.returncode, 'cases': cases}


def main():
    original = SOURCE / REL
    if hashlib.sha256(original.read_bytes()).hexdigest() != EXPECTED:
        raise RuntimeError('Pinned driver changed')
    with tempfile.TemporaryDirectory(prefix='openmw-wp1312-') as temporary:
        directory = Path(temporary)
        candidate = directory / REL
        candidate.parent.mkdir(parents=True)
        candidate.write_bytes(original.read_bytes())
        control = run_case(original, directory)
        patch = ROOT / 'overlays/sdl2-psl1ght-2.31.0/wp1312-unique-controller-connection-ids.patch'
        subprocess.run(['git', 'apply', '--check', '--recount', str(patch)], cwd=directory, check=True)
        subprocess.run(['git', 'apply', '--recount', str(patch)], cwd=directory, check=True)
        fixed = run_case(candidate, directory)
    expected_failures = {'reconnect_has_fresh_id', '64_reconnections_keep_distinct_lifetimes', 'reinit_has_fresh_id'}
    passed = ({key for key, value in control['cases'].items() if not value} == expected_failures
              and fixed['exit_code'] == 0 and all(fixed['cases'].values()))
    result = {'work_package': 'WP-1312', 'control': control, 'candidate': fixed,
              'driver_contract_passed': passed, 'sdl_core_compiled': False,
              'patch_applied_to_live_source': False, 'physical_timeout_recovery_verified': False}
    print(json.dumps(result, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
