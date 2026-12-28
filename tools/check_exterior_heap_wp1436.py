"""Regression-check actual scene movement and idle branches against WP1435."""
import json
import subprocess
from pathlib import Path
from prepare_exterior_heap_wp1436 import ROOT, OUT as SOURCE, HEADER, digest, transform


def methods(scene, name):
    start = scene.index('        mPs3ExteriorResidencyElapsed += duration;')
    gate = scene[start:scene.index('        const float cameraYaw', start)]
    start = scene.index('                    mPs3ExteriorResidencyElapsed = ps3ExteriorResidencyUpdateSeconds')
    finish = scene.index('                    return;', start) + len('                    return;')
    complete = scene[start:finish]
    start = scene.index('        mPs3ExteriorResidencyElapsed = 0.0F;\n        mPs3ExteriorResidencyLastPosition = position;')
    finish = scene.index('\n\n', start)
    position = scene[start:finish]
    return (f'struct {name} : State {{\n'
            'void update(osg::Vec3f position, float duration, bool complete, bool blocked) {\n'
            + gate + '\n++scans;\nif (complete) {\n' + complete + '\n}\n' + position
            + '\nmPs3ExteriorResidencyElapsed = OpenMWPS3::World::ExteriorStreamingRetry::elapsedAfter('
              'blocked, blocked ? 0U : 1U, 0U, ps3ExteriorResidencyUpdateSeconds);\n}\n};\n')


def main():
    out = ROOT / 'artifacts/diagnostics/wp1436-exterior-heap-host-v1'
    assert not out.exists()
    out.mkdir()
    manifest = SOURCE / 'source-manifest.json'
    source = json.loads(manifest.read_bytes())
    row = source['files'][0]
    control, candidate = (Path(row[k]) for k in ('control', 'candidate'))
    before, after = control.read_text(), candidate.read_text()
    assert transform(before) == after
    prior_path = ROOT / 'artifacts/diagnostics/wp1435-exterior-heap-host-v1/result.json'
    prior = json.loads(prior_path.read_bytes())
    assert prior['host_tests_passed'] and prior['asan_ubsan'] and prior['exact_prune_method_extracted']
    for p, h in prior['checked_files_sha256'].items():
        assert digest(p) == h, p
    template = ROOT / 'tests/world/test_streaming_wake_wp1436.cpp'
    cpp, binary, log = (out / p for p in ('exact-scene-wake.cpp', 'test', 'test.out'))
    cpp.write_bytes(template.read_text().replace('/* EXACT_SCENE_METHODS */',
        methods(before, 'Legacy') + methods(after, 'Candidate')).encode())
    command = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
               '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I' + str(ROOT), str(cpp), '-o', str(binary)]
    subprocess.run(command, check=True)
    result = subprocess.run([str(binary)], capture_output=True, text=True)
    log.write_bytes((result.stdout + result.stderr).encode())
    assert result.returncode == 0, result.stderr
    paths = [manifest, control, candidate, prior_path, template, cpp, binary, log, ROOT / HEADER,
             ROOT / 'platform/ps3/world/ExteriorStreamingPolicy.hpp', Path(__file__)]
    report = dict(work_package='WP-1436', host_tests_passed=True, asan_ubsan=True,
        scene_recovery_contract_passed=True, source_transform_matches=True,
        source_manifest_sha256=digest(manifest), actual_scene_gate_and_completion_extracted=True,
        legacy_short_walk_rescan_reproduced=True, fixed_completed_scan_count=10,
        completed_blocked_active_and_movement_tested=True, retained_pruning_checks_verified=True,
        compile_command=command, runtime_tested=False,
        checked_files_sha256={str(p): digest(p) for p in paths})
    (out / 'result.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print(result.stdout, end='')


if __name__ == '__main__':
    main()
