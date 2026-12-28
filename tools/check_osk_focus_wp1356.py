#!/usr/bin/env python3
"""Execute exact SDL driver bodies against a host SDL/PSL1GHT boundary model."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    manifest = json.loads(args.source_manifest.read_bytes())
    original, candidate = Path(manifest['original_source']), Path(manifest['candidate_source'])
    assert digest(original) == manifest['source_sha256']
    assert digest(candidate) == manifest['candidate_sha256']
    harness = ROOT / 'tests/input/psl1ght_osk_focus_wp1356.c'
    output.mkdir(parents=True)
    variants = {}
    for label, source in [('control', original), ('candidate', candidate)]:
        # Preserve every function and line number; only platform includes are
        # supplied by the explicitly mocked host boundary in the harness.
        text = source.read_text()
        body_text, count = re.subn(r'^#include[^\n]*', '', text, flags=re.M)
        assert count == 11
        body = output / (label + '-body.c')
        body.write_text(body_text)
        exe = output / label
        cmd = ['cc', '-std=c11', '-O1', '-g', '-fsanitize=address,undefined',
            '-fno-omit-frame-pointer', '-Werror=implicit-function-declaration',
            '-Werror=int-conversion', '-DWP1356_DRIVER_BODY="' + str(body) + '"',
            str(harness), '-o', str(exe)]
        subprocess.run(cmd, check=True)
        run = subprocess.run([str(exe)], capture_output=True, text=True)
        (output / (label + '.out')).write_text(run.stdout)
        (output / (label + '.err')).write_text(run.stderr)
        print(run.stdout, end='', flush=True)
        cases = dict((name, value == '1') for name, value in re.findall(
            r'WP1356_OSK_CASE name=(\S+) passed=([01])', run.stdout))
        assert len(cases) == 13 and run.returncode in (0, 1) and not run.stderr, run.stderr
        variants[label] = dict(exit_code=run.returncode, cases=cases,
            source_sha256=digest(source), body_sha256=digest(body), compile_command=cmd,
            executable_sha256=digest(exe))
    expected = {'construction_focus_churn', 'active_focus_churn', 'canceled_before_open',
        'reopen_after_unload', 'keyboard_arrives_before_pump',
        'focus_lost_before_commit_delivery', 'quit_cancels_pending_open'}
    failed_control = {k for k, v in variants['control']['cases'].items() if not v}
    passed = failed_control == expected and all(variants['candidate']['cases'].values())
    report = dict(work_package='WP-1356', variants=variants, expected_control_failures=sorted(expected),
        passed=passed, host_boundary='SDL/PSL1GHT types and functions mocked; exact driver bodies compiled',
        diagnostic_autocommit_disabled=True, asan_ubsan=True, ordinary_chargen_accepted=False,
        physical_ps3_evidence=False, checked_files_sha256={str(p.resolve()): digest(p) for p in
            (args.source_manifest, original, candidate, harness, Path(__file__))})
    (output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    return 0 if passed else 1


if __name__ == '__main__': raise SystemExit(main())
